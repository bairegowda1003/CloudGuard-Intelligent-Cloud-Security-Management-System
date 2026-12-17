from datetime import datetime, timedelta, timezone
import json
import unittest

from app.core.security import create_access_token, hash_password
from app.database.session import get_db
from app.main import app
from app.models import AuditLog, User
from app.services.audit_service import (
    clear_auth_failure_coalesce_cache,
    record_audit_event,
)
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class AuthAuditSecurityTests(unittest.TestCase):
    def setUp(self):
        clear_auth_failure_coalesce_cache()
        self.SessionLocal = _create_isolated_session_factory()
        db = self.SessionLocal()
        try:
            self.user, self.account, self.resources, self.seeded_finding = _seed_isolated_db(db)
            self.inactive_user = User(
                full_name="Inactive Operator",
                email="inactive@cloudguard.local",
                password_hash=hash_password("InactivePass!123"),
                role="SECURITY_ANALYST",
                is_active=False,
                created_at=datetime.now(timezone.utc),
            )
            db.add(self.inactive_user)
            db.commit()
            db.refresh(self.inactive_user)

            token, _ = create_access_token(
                user_id=self.user.id,
                email=self.user.email,
                role=self.user.role,
            )
            self.auth_token = token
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
        clear_auth_failure_coalesce_cache()

    def test_1_successful_login_creates_sanitized_audit_record(self):
        code, _, raw = _asgi_request(
            "POST",
            "/api/auth/demo-login?next=/dashboard",
            headers={
                "User-Agent": "CloudGuardTestAgent/1.0",
                "X-Forwarded-For": "203.0.113.99",
            },
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(code, 200)
        login_payload = json.loads(raw)
        issued_token = login_payload["access_token"]

        db = self.SessionLocal()
        try:
            row = (
                db.query(AuditLog)
                .filter(AuditLog.action == "AUTH_LOGIN_SUCCESS")
                .order_by(AuditLog.id.desc())
                .first()
            )
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row.entity_type, "AUTH_SESSION")
            self.assertEqual(row.user_id, self.user.id)
            meta = json.loads(row.metadata_json)
            self.assertEqual(meta["status"], "SUCCESS")
            self.assertEqual(meta["client_ip"], "127.0.0.1")  # Ignores spoofed X-Forwarded-For
            self.assertEqual(meta["http_method"], "POST")
            self.assertEqual(meta["request_path"], "/api/auth/demo-login")  # Query stripped
            self.assertEqual(meta["user_agent"], "CloudGuardTestAgent/1.0")
            self.assertNotIn("TestPass123!", row.metadata_json)
            self.assertNotIn(issued_token, row.metadata_json)
            self.assertNotIn(self.user.password_hash, row.metadata_json)
        finally:
            db.close()

    def test_2_3_4_failed_logins_identical_responses_and_audit_records(self):
        wrong_pw_code, _, wrong_pw_raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "WrongPassword!999"},
        )
        unknown_code, _, unknown_raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": "nonexistent@cloudguard.local", "password": "SomePassword!123"},
        )
        inactive_code, _, inactive_raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.inactive_user.email, "password": "InactivePass!123"},
        )

        # Requirement 4: Identical HTTP 401 responses across wrong password, unknown email, inactive account
        self.assertEqual(wrong_pw_code, 401)
        self.assertEqual(unknown_code, 401)
        self.assertEqual(inactive_code, 401)
        self.assertEqual(wrong_pw_raw, unknown_raw)
        self.assertEqual(wrong_pw_raw, inactive_raw)

        db = self.SessionLocal()
        try:
            failed_logs = (
                db.query(AuditLog)
                .filter(AuditLog.action == "AUTH_LOGIN_FAILED")
                .order_by(AuditLog.id.asc())
                .all()
            )
            self.assertEqual(len(failed_logs), 3)

            # Wrong password, unknown email, and inactive account all keep user_id=None and actor_label="Unauthenticated Client"
            expected_principals = [
                self.user.email,
                "nonexistent@cloudguard.local",
                self.inactive_user.email,
            ]
            for row, expected_principal in zip(failed_logs, expected_principals):
                self.assertIsNone(row.user_id)
                meta = json.loads(row.metadata_json)
                self.assertEqual(meta["status"], "FAILED")
                self.assertEqual(meta["actor_label"], "Unauthenticated Client")
                self.assertEqual(meta["attempted_principal"], expected_principal)
                self.assertNotIn("WrongPassword!999", row.metadata_json)
                self.assertNotIn("SomePassword!123", row.metadata_json)
                self.assertNotIn("InactivePass!123", row.metadata_json)
        finally:
            db.close()

    def test_5_logout_creates_audit_record(self):
        code, _, _ = _asgi_request("POST", "/api/auth/logout", headers=self.auth_headers)
        self.assertEqual(code, 200)

        db = self.SessionLocal()
        try:
            row = (
                db.query(AuditLog)
                .filter(AuditLog.action == "AUTH_LOGOUT")
                .order_by(AuditLog.id.desc())
                .first()
            )
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row.entity_type, "AUTH_SESSION")
            self.assertEqual(row.user_id, self.user.id)
            meta = json.loads(row.metadata_json)
            self.assertEqual(meta["status"], "SUCCESS")
            self.assertEqual(meta["request_path"], "/api/auth/logout")
            self.assertNotIn(self.auth_token, row.metadata_json)
        finally:
            db.close()

    def test_6_7_8_invalid_expired_and_missing_auth_events_logged(self):
        # 6. Invalid JWT
        tampered_jwt = f"{self.auth_token}tampered"
        c_inv, _, _ = _asgi_request(
            "GET",
            "/api/findings?token=secret_query_param",
            headers={"Authorization": f"Bearer {tampered_jwt}"},
        )
        self.assertEqual(c_inv, 401)

        # 7. Expired JWT
        expired_jwt, _ = create_access_token(
            user_id=self.user.id,
            email=self.user.email,
            role=self.user.role,
            expires_delta=timedelta(minutes=-5),
        )
        c_exp, _, _ = _asgi_request(
            "GET",
            "/api/dashboard/summary",
            headers={"Authorization": f"Bearer {expired_jwt}"},
        )
        self.assertEqual(c_exp, 401)

        # 8. Missing Authorization header
        c_unauth, _, _ = _asgi_request("GET", "/api/resources?secret=123")
        self.assertEqual(c_unauth, 401)

        db = self.SessionLocal()
        try:
            inv_row = db.query(AuditLog).filter(AuditLog.action == "AUTH_TOKEN_INVALID").first()
            exp_row = db.query(AuditLog).filter(AuditLog.action == "AUTH_TOKEN_EXPIRED").first()
            unauth_row = db.query(AuditLog).filter(AuditLog.action == "AUTH_UNAUTHORIZED_ACCESS").first()

            self.assertIsNotNone(inv_row)
            self.assertIsNotNone(exp_row)
            self.assertIsNotNone(unauth_row)
            assert inv_row is not None and exp_row is not None and unauth_row is not None

            for row in (inv_row, exp_row, unauth_row):
                self.assertEqual(row.entity_type, "AUTH_SESSION")
                self.assertIsNone(row.user_id)
                self.assertNotIn(tampered_jwt, row.metadata_json)
                self.assertNotIn(expired_jwt, row.metadata_json)
                self.assertNotIn("secret_query_param", row.metadata_json)
                self.assertNotIn("secret=123", row.metadata_json)

            self.assertEqual(json.loads(inv_row.metadata_json)["request_path"], "/api/findings")
            self.assertEqual(json.loads(unauth_row.metadata_json)["status"], "DENIED")
            self.assertEqual(json.loads(unauth_row.metadata_json)["request_path"], "/api/resources")
        finally:
            db.close()

    def test_9_rapid_repeated_unauthorized_requests_are_coalesced(self):
        for _ in range(5):
            code, _, _ = _asgi_request("GET", "/api/compliance/overview")
            self.assertEqual(code, 401)

        db = self.SessionLocal()
        try:
            count = (
                db.query(AuditLog)
                .filter(
                    AuditLog.action == "AUTH_UNAUTHORIZED_ACCESS",
                    AuditLog.entity_id == "/api/compliance/overview",
                )
                .count()
            )
            self.assertEqual(count, 1)
        finally:
            db.close()

    def test_10_11_12_redaction_and_both_read_endpoints_sanitize_metadata(self):
        sample_jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIn0.signaturepart"
        db = self.SessionLocal()
        try:
            # Verify record_audit_event pre-persistence redaction across all required keys + regex
            persisted = record_audit_event(
                db,
                action="AUTH_DIAGNOSTIC_TEST",
                entity_type="AUTH_SESSION",
                entity_id="diag-1",
                description=f"Rejected Bearer super-bearer-tok with jwt {sample_jwt}",
                user_id=None,
                status="FAILED",
                metadata={
                    "password": "secret-password",
                    "password_hash": "pbkdf2_sha256$salt$deadbeef",
                    "secret": "top-secret",
                    "token": "tok-val",
                    "jwt": sample_jwt,
                    "bearer": "bearer-val",
                    "authorization": "Bearer hdr-val",
                    "credential": "cred-val",
                    "passphrase": "phrase-val",
                    "session_id": "sess-123",
                    "api_key": "ak-123",
                    "x-api-key": "xak-123",
                    "private_key": "-----BEGIN PRIVATE KEY-----",
                    "nested": {
                        "message": f"Authorization: Basic abc123 Bearer nested-tok {sample_jwt}",
                        "safe_field": "kept-value",
                    },
                },
                actor_label="Unauthenticated Client",
            )
            self.assertNotIn("secret-password", persisted.metadata_json)
            self.assertNotIn("pbkdf2_sha256", persisted.metadata_json)
            self.assertNotIn("super-bearer-tok", persisted.description)
            self.assertNotIn(sample_jwt, persisted.description)
            self.assertNotIn(sample_jwt, persisted.metadata_json)
            self.assertIn("[REDACTED_JWT]", persisted.description)
            self.assertIn("Bearer [REDACTED]", persisted.description)
            self.assertIn("kept-value", persisted.metadata_json)

            # Also inject raw unsanitized legacy AuditLog directly into SQLite to verify read-time sanitization
            db.add(
                AuditLog(
                    user_id=None,
                    action="AUTH_LEGACY_LEAK_CHECK",
                    entity_type="AUTH_SESSION",
                    entity_id="legacy-1",
                    description=f"Legacy description Bearer legacy-secret {sample_jwt}",
                    metadata_json=json.dumps(
                        {
                            "status": "DENIED",
                            "password": "LegacyPassword!",
                            "password_hash": "pbkdf2_sha256$legacy$hash",
                            "x-api-key": "legacy-x-api-key",
                            "session_id": "legacy-session-id",
                            "passphrase": "legacy-passphrase",
                            "credential": "legacy-cred",
                            "safe_note": "visible-legacy",
                        }
                    ),
                    created_at=datetime.now(timezone.utc),
                )
            )
            db.commit()
        finally:
            db.close()

        # Verify BOTH GET /api/audit-logs and GET /api/monitoring/events sanitize all leaks
        for endpoint in (
            "/api/audit-logs?page_size=50",
            "/api/monitoring/events?page_size=50",
        ):
            code, _, raw = _asgi_request("GET", endpoint, headers=self.auth_headers)
            self.assertEqual(code, 200)
            body_text = raw.decode("utf-8")
            for forbidden in (
                "LegacyPassword!",
                "pbkdf2_sha256$legacy$hash",
                "legacy-x-api-key",
                "legacy-session-id",
                "legacy-passphrase",
                "legacy-cred",
                "legacy-secret",
                sample_jwt,
            ):
                self.assertNotIn(forbidden, body_text, f"{forbidden} leaked on {endpoint}")
            self.assertIn("visible-legacy", body_text)

    def test_13_anonymous_actor_attribution_and_auth_classification_and_status_filter(self):
        # Generate unknown-email login fail + invalid JWT + expired JWT + login success + logout + unauth
        _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": "anon@example.com", "password": "bad"},
        )
        _asgi_request(
            "GET",
            "/api/resources",
            headers={"Authorization": "Bearer invalid.jwt.val"},
        )
        expired_jwt, _ = create_access_token(
            user_id=self.user.id,
            email=self.user.email,
            role=self.user.role,
            expires_delta=timedelta(minutes=-2),
        )
        _asgi_request(
            "GET",
            "/api/findings",
            headers={"Authorization": f"Bearer {expired_jwt}"},
        )
        _asgi_request("GET", "/api/scans")
        login_c, _, login_raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(login_c, 200)
        session_token = json.loads(login_raw)["access_token"]
        _asgi_request("POST", "/api/auth/logout", headers={"Authorization": f"Bearer {session_token}"})

        # Genuine system log (user_id=None, entity_type=SYSTEM) should still show "System"
        db = self.SessionLocal()
        try:
            record_audit_event(
                db,
                action="SYSTEM_MAINTENANCE_PING",
                entity_type="SYSTEM",
                entity_id="sys-001",
                description="Genuine system event",
                user_id=None,
                status="SUCCESS",
            )
        finally:
            db.close()

        # Check GET /api/audit-logs actor attribution & status filters
        c_logs, _, raw_logs = _asgi_request(
            "GET", "/api/audit-logs?page_size=50", headers=self.auth_headers
        )
        self.assertEqual(c_logs, 200)
        logs_items = json.loads(raw_logs)["items"]
        by_action = {item["action"]: item for item in logs_items}

        self.assertEqual(by_action["AUTH_LOGIN_FAILED"]["user_name"], "Unauthenticated Client")
        self.assertNotEqual(by_action["AUTH_LOGIN_FAILED"]["user_name"], "System")
        self.assertEqual(by_action["AUTH_TOKEN_INVALID"]["user_name"], "Unauthenticated Client")
        self.assertEqual(by_action["AUTH_UNAUTHORIZED_ACCESS"]["user_name"], "Unauthenticated Client")
        self.assertEqual(by_action["SYSTEM_MAINTENANCE_PING"]["user_name"], "System")

        # Status filter compatibility (FAILED, DENIED, SUCCESS)
        c_failed, _, raw_failed = _asgi_request(
            "GET", "/api/audit-logs?status=FAILED", headers=self.auth_headers
        )
        self.assertEqual(c_failed, 200)
        failed_items = json.loads(raw_failed)["items"]
        self.assertGreater(len(failed_items), 0)
        self.assertTrue(all(it["status"] == "FAILED" for it in failed_items))

        c_denied, _, raw_denied = _asgi_request(
            "GET", "/api/audit-logs?status=DENIED", headers=self.auth_headers
        )
        self.assertEqual(c_denied, 200)
        denied_items = json.loads(raw_denied)["items"]
        self.assertGreater(len(denied_items), 0)
        self.assertTrue(all(it["status"] == "DENIED" for it in denied_items))

        # Check GET /api/monitoring/events AUTH classification & actor attribution
        c_ev, _, raw_ev = _asgi_request(
            "GET", "/api/monitoring/events?category=AUTH&page_size=50", headers=self.auth_headers
        )
        self.assertEqual(c_ev, 200)
        ev_items = json.loads(raw_ev)["items"]
        ev_by_type = {it["event_type"]: it for it in ev_items}

        self.assertEqual(ev_by_type["AUTH_LOGIN_SUCCESS"]["severity"], "INFO")
        self.assertEqual(ev_by_type["AUTH_LOGOUT"]["severity"], "INFO")
        self.assertEqual(ev_by_type["AUTH_LOGIN_FAILED"]["severity"], "HIGH")
        self.assertEqual(ev_by_type["AUTH_TOKEN_INVALID"]["severity"], "HIGH")
        self.assertEqual(ev_by_type["AUTH_UNAUTHORIZED_ACCESS"]["severity"], "HIGH")
        self.assertEqual(ev_by_type["AUTH_TOKEN_EXPIRED"]["severity"], "WARNING")
        self.assertEqual(ev_by_type["AUTH_UNAUTHORIZED_ACCESS"]["actor"], "Unauthenticated Client")
        self.assertTrue(all(it["category"] == "AUTH" for it in ev_items))

        # Check GET /api/monitoring/alerts?category=AUTH surfaces grouped auth alerts
        c_alerts, _, raw_alerts = _asgi_request(
            "GET", "/api/monitoring/alerts?category=AUTH", headers=self.auth_headers
        )
        self.assertEqual(c_alerts, 200)
        auth_alerts = json.loads(raw_alerts)["alerts"]
        alert_codes = {a["entity_code"] for a in auth_alerts}
        self.assertIn("AUTH_LOGIN_FAILED", alert_codes)
        self.assertIn("AUTH_TOKEN_INVALID", alert_codes)
        self.assertIn("AUTH_UNAUTHORIZED_ACCESS", alert_codes)
        self.assertTrue(all(a["category"] == "AUTH" for a in auth_alerts))

        # Check Dashboard recent activity also avoids labeling anonymous auth as System
        c_dash, _, raw_dash = _asgi_request(
            "GET", "/api/dashboard/analytics", headers=self.auth_headers
        )
        self.assertEqual(c_dash, 200)
        recent = json.loads(raw_dash)["recent_activity"]
        auth_recent = [r for r in recent if "Auth " in r["title"]]
        self.assertGreater(len(auth_recent), 0)
        for act in auth_recent:
            if "Login Failed" in act["title"] or "Unauthorized" in act["title"] or "Token" in act["title"]:
                self.assertNotEqual(act["actor"], "System")

    def test_14_existing_audit_and_assessment_workflows_remain_compatible(self):
        c_assess, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(c_assess, 200)

        c_logs, _, raw_logs = _asgi_request(
            "GET", "/api/audit-logs?entity_type=SCAN_RUN", headers=self.auth_headers
        )
        self.assertEqual(c_logs, 200)
        items = json.loads(raw_logs)["items"]
        self.assertGreater(len(items), 0)
        self.assertEqual(items[0]["action"], "ASSESSMENT_SCAN_COMPLETED")
        self.assertEqual(items[0]["user_name"], self.user.full_name)

    def test_15_historical_failed_login_normalizes_actor_across_endpoints_without_db_edit(self):
        # Insert a legacy/historical AUTH_LOGIN_FAILED row with non-null user_id & user actor_label
        now = datetime.now(timezone.utc)
        db = self.SessionLocal()
        try:
            legacy_fail = AuditLog(
                user_id=self.user.id,
                action="AUTH_LOGIN_FAILED",
                entity_type="AUTH_SESSION",
                entity_id=self.user.email,
                description="Rejected local demonstration authentication attempt.",
                metadata_json=json.dumps(
                    {
                        "failure_reason": "INVALID_CREDENTIALS",
                        "attempted_principal": self.user.email,
                        "auth_method": "LOCAL_JWT",
                        "status": "FAILED",
                        "simulated": True,
                        "actor_label": self.user.full_name,
                    }
                ),
                created_at=now + timedelta(seconds=5),
            )
            db.add(legacy_fail)
            db.commit()
            legacy_id = legacy_fail.id
        finally:
            db.close()

        # Also record valid authenticated login & logout (using its own session token)
        login_c, _, login_raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(login_c, 200)
        session_token = json.loads(login_raw)["access_token"]
        self.assertEqual(
            _asgi_request("POST", "/api/auth/logout", headers={"Authorization": f"Bearer {session_token}"})[0],
            200,
        )

        # 1. Verify /api/audit-logs
        c_logs, _, raw_logs = _asgi_request(
            "GET", "/api/audit-logs?entity_type=AUTH_SESSION&page_size=25", headers=self.auth_headers
        )
        self.assertEqual(c_logs, 200)
        logs_items = json.loads(raw_logs)["items"]
        legacy_api = next(it for it in logs_items if it["id"] == legacy_id)
        self.assertEqual(legacy_api["user_name"], "Unauthenticated Client")
        self.assertIsNone(legacy_api["user_email"])
        self.assertEqual(legacy_api["metadata"]["attempted_principal"], self.user.email)

        login_ok = next(it for it in logs_items if it["action"] == "AUTH_LOGIN_SUCCESS")
        logout_ok = next(it for it in logs_items if it["action"] == "AUTH_LOGOUT")
        self.assertEqual(login_ok["user_name"], self.user.full_name)
        self.assertEqual(login_ok["user_email"], self.user.email)
        self.assertEqual(logout_ok["user_name"], self.user.full_name)
        self.assertEqual(logout_ok["user_email"], self.user.email)

        # 2. Verify /api/monitoring/events
        c_ev, _, raw_ev = _asgi_request(
            "GET", "/api/monitoring/events?category=AUTH&page_size=25", headers=self.auth_headers
        )
        self.assertEqual(c_ev, 200)
        ev_items = json.loads(raw_ev)["items"]
        legacy_ev = next(it for it in ev_items if it["event_id"] == f"audit-{legacy_id}")
        self.assertEqual(legacy_ev["actor"], "Unauthenticated Client")
        self.assertEqual(legacy_ev["details"]["attempted_principal"], self.user.email)

        login_ev = next(it for it in ev_items if it["event_type"] == "AUTH_LOGIN_SUCCESS")
        logout_ev = next(it for it in ev_items if it["event_type"] == "AUTH_LOGOUT")
        self.assertEqual(login_ev["actor"], self.user.full_name)
        self.assertEqual(logout_ev["actor"], self.user.full_name)

        # 3. Verify /api/dashboard/analytics
        c_dash, _, raw_dash = _asgi_request(
            "GET", "/api/dashboard/analytics", headers=self.auth_headers
        )
        self.assertEqual(c_dash, 200)
        recent = json.loads(raw_dash)["recent_activity"]
        legacy_dash = next(it for it in recent if it["id"] == f"audit-{legacy_id}")
        self.assertEqual(legacy_dash["actor"], "Unauthenticated Client")

        # 4. Confirm the historical SQLite row was preserved untouched (not rewritten or deleted)
        db = self.SessionLocal()
        try:
            persisted = db.query(AuditLog).filter(AuditLog.id == legacy_id).first()
            self.assertIsNotNone(persisted)
            assert persisted is not None
            self.assertEqual(persisted.user_id, self.user.id)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
