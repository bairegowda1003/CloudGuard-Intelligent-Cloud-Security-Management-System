import json
import unittest
from unittest.mock import patch

from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app
from app.models import CloudResource, SecurityFinding
from app.services.assessment_service import run_simulated_assessment
from app.services.risk_scoring_service import (
    backfill_finding_risk_metadata,
    calculate_security_posture_score,
    classify_priority,
    compute_resource_risk_summary,
    evaluate_finding_risk,
)
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class RiskScoringServiceTests(unittest.TestCase):
    def setUp(self):
        self.SessionLocal = _create_isolated_session_factory()
        db = self.SessionLocal()
        try:
            self.user, self.account, self.resources, self.seeded_finding = _seed_isolated_db(db)
            token, _ = create_access_token(
                user_id=self.user.id,
                email=self.user.email,
                role=self.user.role,
            )
            self.auth_headers = {"Authorization": f"Bearer {token}"}
        finally:
            db.close()

        def _override_get_db():
            session = self.SessionLocal()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = _override_get_db

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_contextual_finding_risk_scoring_and_priority_tiers(self):
        prod_exposed = evaluate_finding_risk(
            base_score=9.0,
            severity="CRITICAL",
            environment="Production (Simulated)",
            raw_config={"public_access_block": False, "acl": "public-read"},
            evidence={"public_access_blocked": False},
            rule_id="STO-001",
        )
        staging_internal = evaluate_finding_risk(
            base_score=9.0,
            severity="CRITICAL",
            environment="Staging (Simulated)",
            raw_config={},
            evidence={},
            rule_id=None,
        )

        self.assertGreater(prod_exposed.risk_score, staging_internal.risk_score)
        self.assertLessEqual(prod_exposed.risk_score, 10.0)
        self.assertEqual(prod_exposed.priority, "P1")
        self.assertTrue(prod_exposed.is_publicly_exposed)
        self.assertTrue(
            any("Production" in r for r in prod_exposed.reasons),
            "Expected human-readable production impact explanation",
        )
        self.assertTrue(
            any("public internet" in r.lower() for r in prod_exposed.reasons),
            "Expected public exposure explanation",
        )
        self.assertEqual(
            classify_priority(risk_score=7.5, severity="HIGH"),
            "P2",
        )
        self.assertEqual(
            classify_priority(risk_score=5.0, severity="MEDIUM"),
            "P3",
        )
        self.assertEqual(
            classify_priority(risk_score=2.5, severity="LOW"),
            "P4",
        )

    def test_resource_risk_index_and_posture_bounds(self):
        clean_summary = compute_resource_risk_summary(1, [])
        self.assertEqual(clean_summary.risk_score, 0.0)
        self.assertEqual(clean_summary.risk_grade, "LOW")
        self.assertIsNone(clean_summary.highest_priority)

        f1 = SecurityFinding(
            id=1,
            scan_run_id=1,
            resource_id=1,
            finding_code="F1",
            source="ENGINE",
            title="Critical Finding",
            description="d",
            category="Storage Security",
            severity="CRITICAL",
            priority="P1",
            priority_rank=1,
            risk_score=10.0,
            status="OPEN",
            evidence_json="{}",
            recommendation="fix",
        )
        f2 = SecurityFinding(
            id=2,
            scan_run_id=1,
            resource_id=1,
            finding_code="F2",
            source="ENGINE",
            title="High Finding",
            description="d",
            category="Storage Security",
            severity="HIGH",
            priority="P2",
            priority_rank=2,
            risk_score=7.5,
            status="OPEN",
            evidence_json="{}",
            recommendation="fix",
        )
        risky_summary = compute_resource_risk_summary(1, [f1, f2])
        self.assertGreater(risky_summary.risk_score, 50.0)
        self.assertLessEqual(risky_summary.risk_score, 100.0)
        self.assertEqual(risky_summary.highest_priority, "P1")
        self.assertTrue(len(risky_summary.reasons) >= 1)

        posture = calculate_security_posture_score([0.0, risky_summary.risk_score])
        self.assertGreaterEqual(posture, 0.0)
        self.assertLessEqual(posture, 100.0)

    def test_engine_vs_seeded_separation_and_consistent_posture(self):
        # Before any ENGINE scan runs, dashboard uses SEEDED baseline
        code, _, body = _asgi_request(
            "GET", "/api/dashboard/summary", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        pre_summary = json.loads(body)
        self.assertEqual(pre_summary["scoring_source"], "SEEDED")

        # Run assessment engine
        code, _, body = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, dash_sum_raw = _asgi_request(
            "GET", "/api/dashboard/summary", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        dash_sum = json.loads(dash_sum_raw)

        code, _, dash_ana_raw = _asgi_request(
            "GET", "/api/dashboard/analytics", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        dash_ana = json.loads(dash_ana_raw)

        code, _, assess_raw = _asgi_request(
            "GET", "/api/assessment/summary", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        assess_sum = json.loads(assess_raw)

        # Single source of truth across Dashboard summary, analytics, and assessment summary
        self.assertEqual(dash_sum["scoring_source"], "ENGINE")
        self.assertEqual(dash_ana["scoring_source"], "ENGINE")
        self.assertEqual(dash_sum["security_score"], assess_sum["engine_posture_score"])
        self.assertEqual(dash_sum["priority_distribution"], dash_ana["priority_distribution"])
        self.assertEqual(dash_sum["priority_distribution"], assess_sum["priority_distribution"])
        self.assertEqual(
            dash_sum["open_findings"],
            sum(p["count"] for p in dash_ana["findings_by_severity"]),
        )
        # SEEDED finding from isolated fixture must remain untouched
        self.assertEqual(dash_sum["seeded_open_findings"], 1)

    def test_hardening_s3_and_reassessing_improves_scores(self):
        # Mark fixture bucket as editable simulated resource
        db = self.SessionLocal()
        try:
            b = db.query(CloudResource).filter(CloudResource.id == self.resources[0].id).first()
            cfg = json.loads(b.configuration_json)
            cfg["simulated"] = True
            b.configuration_json = json.dumps(cfg)
            db.commit()
        finally:
            db.close()

        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, pre_dash_raw = _asgi_request(
            "GET", "/api/dashboard/summary", headers=self.auth_headers
        )
        pre_posture = json.loads(pre_dash_raw)["security_score"]

        bucket_id = self.resources[0].id
        code, _, pre_res_raw = _asgi_request(
            "GET", f"/api/resources/{bucket_id}", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        pre_bucket_risk = json.loads(pre_res_raw)["risk_score"]
        self.assertGreater(pre_bucket_risk, 0.0)

        # Harden S3 bucket configuration
        code, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{bucket_id}/configuration",
            headers=self.auth_headers,
            json_body={
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "acl": "private",
                    "encryption": "AES256",
                    "versioning": "Enabled",
                    "server_access_logging": True,
                }
            },
        )
        self.assertEqual(code, 200)

        # Re-assess to detect remediation
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, post_res_raw = _asgi_request(
            "GET", f"/api/resources/{bucket_id}", headers=self.auth_headers
        )
        post_bucket_risk = json.loads(post_res_raw)["risk_score"]

        code, _, post_dash_raw = _asgi_request(
            "GET", "/api/dashboard/summary", headers=self.auth_headers
        )
        post_posture = json.loads(post_dash_raw)["security_score"]

        self.assertLess(post_bucket_risk, pre_bucket_risk)
        self.assertGreater(post_posture, pre_posture)

    def test_findings_priority_api_and_backfill_idempotency(self):
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, raw = _asgi_request(
            "GET", "/api/findings?priority=P1&source=ENGINE", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        payload = json.loads(raw)
        self.assertGreater(payload["total"], 0)
        for item in payload["items"]:
            self.assertEqual(item["priority"], "P1")
            self.assertTrue(len(item["risk_reasons"]) >= 1)

        first_id = payload["items"][0]["id"]
        code, _, detail_raw = _asgi_request(
            "GET", f"/api/findings/{first_id}", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        detail = json.loads(detail_raw)
        self.assertEqual(detail["priority"], "P1")
        self.assertTrue(detail["priority_label"].startswith("P1"))
        self.assertIn("base_score", detail["risk_factors"])

        db = self.SessionLocal()
        try:
            backfill_finding_risk_metadata(db)
            snap_after_first = {
                f.id: (f.risk_score, f.priority, f.status)
                for f in db.query(SecurityFinding).all()
            }
            self.assertEqual(snap_after_first[1][1], "P1")
            backfill_finding_risk_metadata(db)
            snap_after_second = {
                f.id: (f.risk_score, f.priority, f.status)
                for f in db.query(SecurityFinding).all()
            }
            self.assertEqual(snap_after_first, snap_after_second)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
