from datetime import datetime, timezone
import json
import unittest

from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app
from app.models import CloudResource, ScanRuleResult, SecurityFinding
from app.services.compliance_service import (
    get_compliance_overview,
    get_framework_detail,
)
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class ComplianceAssessmentTests(unittest.TestCase):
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

    def test_compliance_endpoints_require_authentication(self):
        for ep in (
            "/api/compliance/overview",
            "/api/compliance/frameworks/CIS_AWS",
            "/api/compliance/frameworks/AWS_FSBP",
            "/api/compliance/frameworks/NIST_CSF",
        ):
            code, _, _ = _asgi_request("GET", ep)
            self.assertEqual(code, 401, f"Expected 401 for unauthenticated {ep}")

    def test_persists_pass_fail_not_assessed_and_preserves_history(self):
        # Set bucket-vuln to audit_logging_enabled=None so LOG-001 yields NOT_ASSESSED on all 6 resources,
        # while sg-private-secure yields PASS on NET-001/NET-002/NET-003.
        db = self.SessionLocal()
        try:
            bucket = db.query(CloudResource).filter(CloudResource.id == self.resources[0].id).first()
            cfg = json.loads(bucket.configuration_json)
            cfg.pop("audit_logging_enabled", None)
            cfg["simulated"] = True
            bucket.configuration_json = json.dumps(cfg)
            db.commit()
        finally:
            db.close()

        # Scan 1 (vulnerable bucket)
        code, _, scan1_raw = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)
        scan1 = json.loads(scan1_raw)

        db = self.SessionLocal()
        try:
            rows_scan1 = (
                db.query(ScanRuleResult)
                .filter(ScanRuleResult.scan_run_id == scan1["id"])
                .all()
            )
            statuses = {r.status for r in rows_scan1}
            self.assertEqual(statuses, {"PASS", "FAIL", "NOT_ASSESSED"})
            self.assertEqual(len(rows_scan1), scan1["total_rules_evaluated"])

            # Check CIS-3.1 (LOG-001) is strictly NOT_ASSESSED and NOT counted as PASS
            cis1 = get_framework_detail(db, "CIS_AWS", scan_id=scan1["id"])
            cis_log = next(c for c in cis1["controls"] if c["control_id"] == "CIS-3.1")
            self.assertEqual(cis_log["status"], "NOT_ASSESSED")
            self.assertEqual(cis_log["passed_checks"], 0)
            self.assertEqual(cis_log["not_assessed_checks"], 6)

            fw1 = cis1["framework"]
            self.assertEqual(
                fw1["assessed_controls"],
                fw1["compliant_controls"] + fw1["non_compliant_controls"],
            )
            self.assertEqual(
                fw1["total_controls"],
                fw1["assessed_controls"] + fw1["not_assessed_controls"],
            )
            expected_pct = round(
                (fw1["compliant_controls"] / fw1["assessed_controls"]) * 100.0, 1
            )
            self.assertEqual(fw1["compliance_percentage"], expected_pct)
        finally:
            db.close()

        # Harden S3 bucket -> run Scan 2
        bucket_id = self.resources[0].id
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

        code, _, scan2_raw = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)
        scan2 = json.loads(scan2_raw)

        # Verify Scan 2 improves CIS_AWS compliance while Scan 1 historical snapshot stays non-compliant for CIS-2.1.5
        code, _, c1_raw = _asgi_request(
            "GET",
            f"/api/compliance/frameworks/CIS_AWS?scan_id={scan1['id']}",
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        c1_detail = json.loads(c1_raw)

        code, _, c2_raw = _asgi_request(
            "GET",
            f"/api/compliance/frameworks/CIS_AWS?scan_id={scan2['id']}",
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        c2_detail = json.loads(c2_raw)

        s3_ctrl_1 = next(c for c in c1_detail["controls"] if c["control_id"] == "CIS-2.1.5")
        s3_ctrl_2 = next(c for c in c2_detail["controls"] if c["control_id"] == "CIS-2.1.5")
        self.assertEqual(s3_ctrl_1["status"], "NON_COMPLIANT")
        self.assertEqual(s3_ctrl_2["status"], "COMPLIANT")
        self.assertGreater(
            c2_detail["framework"]["compliance_percentage"],
            c1_detail["framework"]["compliance_percentage"],
        )

    def test_seeded_findings_never_affect_compliance_scores(self):
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, before_raw = _asgi_request(
            "GET", "/api/compliance/overview", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        before = json.loads(before_raw)

        # Insert extra CRITICAL SEEDED findings; compliance must stay identical
        db = self.SessionLocal()
        try:
            db.add(
                SecurityFinding(
                    scan_run_id=self.seeded_finding.scan_run_id,
                    resource_id=self.resources[1].id,
                    finding_code="CG-SIM-SEED-EXTRA-999",
                    source="SEEDED",
                    rule_id=None,
                    title="Extra seeded finding",
                    description="Demo only",
                    category="Storage Security",
                    severity="CRITICAL",
                    risk_score=9.8,
                    status="OPEN",
                    evidence_json="{}",
                    recommendation="Ignore in engine compliance",
                    detected_at=datetime.now(timezone.utc),
                )
            )
            db.commit()
        finally:
            db.close()

        code, _, after_raw = _asgi_request(
            "GET", "/api/compliance/overview", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        after = json.loads(after_raw)

        self.assertEqual(after["seeded_findings_excluded"], 2)
        self.assertEqual(
            after["overall_compliance_percentage"],
            before["overall_compliance_percentage"],
        )
        self.assertEqual(after["frameworks"], before["frameworks"])

    def test_reports_overview_includes_compliance_summary(self):
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, raw = _asgi_request(
            "GET", "/api/reports/overview", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        rep = json.loads(raw)
        cs = rep["compliance_summary"]
        self.assertIsNotNone(cs)
        self.assertEqual(len(cs["frameworks"]), 3)
        self.assertEqual(
            {fw["framework_code"] for fw in cs["frameworks"]},
            {"CIS_AWS", "AWS_FSBP", "NIST_CSF"},
        )
        self.assertGreaterEqual(len(cs["controls"]), 30)


if __name__ == "__main__":
    unittest.main()
