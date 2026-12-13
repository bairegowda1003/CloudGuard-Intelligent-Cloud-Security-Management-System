from datetime import datetime, timezone
import json
import unittest

from app.core.security import create_access_token, hash_password
from app.database.session import get_db
from app.main import app
from app.models import AuditLog, CloudResource, ScanRun, User
from app.services.compliance_service import get_compliance_overview
from app.services.risk_scoring_service import get_posture_metrics
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class ObservabilityBackendTests(unittest.TestCase):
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

    def test_monitoring_endpoints_require_auth_and_health_stays_minimal(self):
        for ep in (
            "/api/monitoring/overview",
            "/api/monitoring/events",
            "/api/monitoring/alerts",
            f"/api/resources/{self.resources[0].id}/timeline",
        ):
            code, _, _ = _asgi_request("GET", ep)
            self.assertEqual(code, 401, f"Expected 401 for unauthenticated {ep}")

        h_code, _, h_raw = _asgi_request("GET", "/api/health")
        self.assertEqual(h_code, 200)
        h_str = h_raw.decode("utf-8")
        h_data = json.loads(h_str)
        self.assertEqual(h_data["environment_mode"], "LOCAL_SIMULATION")
        self.assertNotIn("table_counts", h_data)
        self.assertNotIn("alerts", h_data)
        self.assertNotIn(self.user.email, h_str)

    def test_events_aggregation_redetected_filter_and_secret_redaction(self):
        # Run 2 assessments back-to-back to generate DETECTED_NEW (scan 1) + RE_DETECTED (scan 2)
        self.assertEqual(
            _asgi_request("POST", "/api/scans/assessment", headers=self.auth_headers, json_body={})[0],
            200,
        )
        self.assertEqual(
            _asgi_request("POST", "/api/scans/assessment", headers=self.auth_headers, json_body={})[0],
            200,
        )

        # Inject a synthetic AuditLog with sensitive-looking keys in metadata_json to test redaction
        db = self.SessionLocal()
        try:
            db.add(
                AuditLog(
                    user_id=self.user.id,
                    action="AUTH_CHECK_EVENT",
                    entity_type="SYSTEM",
                    entity_id="auth-check",
                    description="Test event for redaction",
                    metadata_json=json.dumps(
                        {
                            "status": "SUCCESS",
                            "password": "SuperSecretPassword123",
                            "jwt_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.fake",
                            "authorization": "Bearer leaked-header",
                            "safe_key": "visible-value",
                        }
                    ),
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()
        finally:
            db.close()

        # Default events feed excludes noisy RE_DETECTED rows
        code, _, raw_default = _asgi_request(
            "GET", "/api/monitoring/events?page_size=100", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        raw_default_str = raw_default.decode("utf-8")
        ev_default = json.loads(raw_default_str)
        self.assertFalse(ev_default["include_redetected"])
        sources = {it["event_source"] for it in ev_default["items"]}
        self.assertEqual(sources, {"AUDIT_LOG", "SCAN_FINDING_EVENT", "SCAN_RUN"})
        self.assertFalse(any(it["event_type"] == "RE_DETECTED" for it in ev_default["items"]))

        # Sensitive fields must never leak
        self.assertNotIn("SuperSecretPassword123", raw_default_str)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.fake", raw_default_str)
        self.assertNotIn("Bearer leaked-header", raw_default_str)
        self.assertIn("visible-value", raw_default_str)

        # Including RE_DETECTED returns the re-detected scan events cleanly
        code, _, raw_all = _asgi_request(
            "GET",
            "/api/monitoring/events?include_redetected=true&page_size=100",
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        ev_all = json.loads(raw_all)
        self.assertTrue(ev_all["include_redetected"])
        self.assertTrue(any(it["event_type"] == "RE_DETECTED" for it in ev_all["items"]))

        # Filter by category
        code, _, raw_assess = _asgi_request(
            "GET",
            "/api/monitoring/events?category=ASSESSMENT",
            headers=self.auth_headers,
        )
        self.assertEqual(code, 200)
        assess_items = json.loads(raw_assess)["items"]
        self.assertGreater(len(assess_items), 0)
        self.assertTrue(all(it["category"] == "ASSESSMENT" for it in assess_items))

    def test_alerts_generation_trends_and_p5_p6_consistency(self):
        # Mark fixture S3 bucket editable & run Scan 1
        bucket_id = self.resources[0].id
        db = self.SessionLocal()
        try:
            b = db.query(CloudResource).filter(CloudResource.id == bucket_id).first()
            cfg = json.loads(b.configuration_json)
            cfg["simulated"] = True
            b.configuration_json = json.dumps(cfg)
            # Also add a FAILED ScanRun to confirm FAILED assessment alert generation
            db.add(
                ScanRun(
                    cloud_account_id=self.account.id,
                    scan_name="CG-ASSESS-ERR",
                    scan_type="Simulated Rules Assessment",
                    scan_source="ASSESSMENT_ENGINE",
                    scan_status="FAILED",
                    error_message="Simulated normalizer timeout",
                    started_at=datetime.now(timezone.utc),
                    completed_at=datetime.now(timezone.utc),
                )
            )
            db.commit()
        finally:
            db.close()

        self.assertEqual(
            _asgi_request("POST", "/api/scans/assessment", headers=self.auth_headers, json_body={})[0],
            200,
        )

        # Propose remediation on an OPEN ENGINE finding + edit S3 bucket + run Scan 2
        f_open = json.loads(
            _asgi_request("GET", "/api/findings?source=ENGINE&status=OPEN", headers=self.auth_headers)[2]
        )["items"][0]
        self.assertEqual(
            _asgi_request(
                "POST",
                "/api/remediations/propose",
                headers=self.auth_headers,
                json_body={"finding_id": f_open["id"]},
            )[0],
            200,
        )
        self.assertEqual(
            _asgi_request(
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
            )[0],
            200,
        )
        self.assertEqual(
            _asgi_request("POST", "/api/scans/assessment", headers=self.auth_headers, json_body={})[0],
            200,
        )

        # Verify Alerts contain CRITICAL_FINDING, ASSESSMENT_FAILURE, REMEDIATION_PENDING, CONFIG_CHANGE
        code, _, alerts_raw = _asgi_request(
            "GET", "/api/monitoring/alerts", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        alerts_payload = json.loads(alerts_raw)
        cats = {a["category"] for a in alerts_payload["alerts"]}
        self.assertIn("CRITICAL_FINDING", cats)
        self.assertIn("ASSESSMENT_FAILURE", cats)
        self.assertIn("REMEDIATION_PENDING", cats)
        self.assertIn("CONFIG_CHANGE", cats)

        # Verify Monitoring Overview aligns strictly with P5 posture & P6 compliance
        code, _, ov_raw = _asgi_request(
            "GET", "/api/monitoring/overview", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        ov = json.loads(ov_raw)
        db = self.SessionLocal()
        try:
            p5 = get_posture_metrics(db)
            p6 = get_compliance_overview(db)
        finally:
            db.close()

        self.assertEqual(ov["security_posture"], p5["security_score"])
        self.assertEqual(ov["compliance_percentage"], p6["overall_compliance_percentage"])
        self.assertGreaterEqual(len(ov["historical_trends"]), 2)
        engine_trends = [t for t in ov["historical_trends"] if t["scan_source"] == "ASSESSMENT_ENGINE" and t["scan_status"] == "COMPLETED"]
        self.assertEqual(len(engine_trends), 2)
        self.assertGreater(engine_trends[-1]["security_posture"], engine_trends[0]["security_posture"])
        self.assertGreater(engine_trends[-1]["compliance_percentage"], engine_trends[0]["compliance_percentage"])

        # Verify Resource Timeline for bucket_id (chronological newest first)
        code, _, tl_raw = _asgi_request(
            "GET", f"/api/resources/{bucket_id}/timeline", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        tl = json.loads(tl_raw)
        self.assertEqual(tl["resource_id"], bucket_id)
        ev_types = {e["event_type"] for e in tl["events"]}
        self.assertIn("SIMULATED_RESOURCE_CONFIGURATION_UPDATED", ev_types)
        self.assertIn("FINDING_DETECTED_NEW", ev_types)
        self.assertIn("FINDING_RESOLVED", ev_types)
        self.assertIn("ASSESSMENT_EVALUATED", ev_types)
        timestamps = [e["timestamp"] for e in tl["events"]]
        self.assertEqual(timestamps, sorted(timestamps, reverse=True))

        # Non-existent resource returns 404
        self.assertEqual(
            _asgi_request("GET", "/api/resources/999999/timeline", headers=self.auth_headers)[0],
            404,
        )

    def test_empty_database_handled_cleanly(self):
        EmptySession = _create_isolated_session_factory()
        db = EmptySession()
        try:
            u = User(
                full_name="Empty Admin",
                email="empty@cloudguard.local",
                password_hash=hash_password("EmptyPass123!"),
                role="SECURITY_ADMIN",
                is_active=True,
                created_at=datetime.now(timezone.utc),
            )
            db.add(u)
            db.commit()
            token, _ = create_access_token(user_id=u.id, email=u.email, role=u.role)
            headers = {"Authorization": f"Bearer {token}"}
        finally:
            db.close()

        def _override_empty():
            s = EmptySession()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = _override_empty

        code, _, ov_raw = _asgi_request("GET", "/api/monitoring/overview", headers=headers)
        self.assertEqual(code, 200)
        ov = json.loads(ov_raw)
        self.assertEqual(ov["security_posture"], 100.0)
        self.assertEqual(ov["risk_index"], 0.0)
        self.assertIsNone(ov["latest_scan"])
        self.assertEqual(ov["historical_trends"], [])
        self.assertEqual(ov["alert_summary"]["total"], 0)

        code, _, ev_raw = _asgi_request("GET", "/api/monitoring/events", headers=headers)
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(ev_raw)["total"], 0)

        code, _, al_raw = _asgi_request("GET", "/api/monitoring/alerts", headers=headers)
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(al_raw)["total"], 0)


if __name__ == "__main__":
    unittest.main()
