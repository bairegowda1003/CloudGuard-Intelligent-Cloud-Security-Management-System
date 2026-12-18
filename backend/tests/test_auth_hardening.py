import asyncio
from datetime import datetime, timedelta, timezone
import json
import unittest
from unittest.mock import patch

import jwt
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.rate_limit import (
    check_login_rate_limit,
    clear_login_rate_limits,
    record_failed_login_attempt,
)
from app.core.security import (
    clear_revoked_tokens_cache,
    create_access_token,
    hash_password,
    verify_password,
)
from app.database.session import get_db
from app.main import app, create_application
from app.models import AuditLog, User
from app.services.audit_service import clear_auth_failure_coalesce_cache
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


def _raw_asgi_request_without_content_length(method: str, path: str, body_bytes: bytes) -> tuple[int, dict[str, str], bytes]:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 50001),
        "server": ("127.0.0.1", 8000),
    }
    chunk_size = 4096
    chunks = [body_bytes[i : i + chunk_size] for i in range(0, len(body_bytes), chunk_size)] or [b""]
    idx = 0
    status_code = 500
    resp_headers: dict[str, str] = {}
    resp_chunks: list[bytes] = []

    async def receive():
        nonlocal idx
        if idx < len(chunks):
            chunk = chunks[idx]
            idx += 1
            return {"type": "http.request", "body": chunk, "more_body": idx < len(chunks)}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
            for hk, hv in message.get("headers", []):
                resp_headers[hk.decode("latin-1").lower()] = hv.decode("latin-1")
        elif message["type"] == "http.response.body":
            resp_chunks.append(message.get("body", b""))

    asyncio.run(app(scope, receive, send))
    return status_code, resp_headers, b"".join(resp_chunks)


class AuthHardeningTests(unittest.TestCase):
    def setUp(self):
        clear_auth_failure_coalesce_cache()
        clear_revoked_tokens_cache()
        clear_login_rate_limits()
        self.SessionLocal = _create_isolated_session_factory()
        db = self.SessionLocal()
        try:
            self.user, self.account, self.resources, self.seeded_finding = _seed_isolated_db(db)
            self.inactive_user = User(
                full_name="Inactive Operator",
                email="inactive-hardening@cloudguard.local",
                password_hash=hash_password("InactivePass123!"),
                role="SECURITY_ANALYST",
                is_active=False,
                created_at=datetime.now(timezone.utc),
            )
            db.add(self.inactive_user)
            db.commit()
            db.refresh(self.inactive_user)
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
        clear_revoked_tokens_cache()
        clear_login_rate_limits()

    def test_1_2_3_4_login_logout_revokes_jwt_and_blocks_reuse(self):
        # 1. Successful login
        code, hdrs, raw = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(hdrs.get("cache-control"), "no-store")
        token = json.loads(raw)["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}"}

        # Token accesses protected endpoint before logout
        self.assertEqual(_asgi_request("GET", "/api/auth/me", headers=auth_headers)[0], 200)

        # 3. Logout revokes token
        out_code, out_hdrs, _ = _asgi_request("POST", "/api/auth/logout", headers=auth_headers)
        self.assertEqual(out_code, 200)
        self.assertEqual(out_hdrs.get("cache-control"), "no-store")

        # 4. Revoked JWT is rejected across protected endpoints
        for ep in ("/api/auth/me", "/api/resources", "/api/findings"):
            c_rev, _, raw_rev = _asgi_request("GET", ep, headers=auth_headers)
            self.assertEqual(c_rev, 401, f"Revoked token should be rejected on {ep}")
            self.assertIn("revoked", raw_rev.decode("utf-8").lower())

        db = self.SessionLocal()
        try:
            rev_audit = db.query(AuditLog).filter(AuditLog.action == "AUTH_TOKEN_REVOKED").first()
            self.assertIsNotNone(rev_audit)
            assert rev_audit is not None
            self.assertNotIn(token, rev_audit.metadata_json)
            logout_audit = db.query(AuditLog).filter(AuditLog.action == "AUTH_LOGOUT").first()
            self.assertIsNotNone(logout_audit)
            assert logout_audit is not None
            self.assertNotIn(token, logout_audit.metadata_json)
            self.assertTrue(json.loads(logout_audit.metadata_json)["revocation_applied"])
        finally:
            db.close()

    def test_5_6_expired_and_missing_or_invalid_jti_rejected(self):
        # 5. Expired token rejected
        expired_jwt, _ = create_access_token(
            user_id=self.user.id,
            email=self.user.email,
            role=self.user.role,
            expires_delta=timedelta(minutes=-5),
        )
        self.assertEqual(
            _asgi_request("GET", "/api/auth/me", headers={"Authorization": f"Bearer {expired_jwt}"})[0],
            401,
        )

        # 6a. Signed HS256 token missing 'jti' claim rejected
        now = datetime.now(timezone.utc)
        no_jti_token = jwt.encode(
            {
                "sub": str(self.user.id),
                "email": self.user.email,
                "role": self.user.role,
                "type": "access",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=15)).timestamp()),
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        self.assertEqual(
            _asgi_request("GET", "/api/resources", headers={"Authorization": f"Bearer {no_jti_token}"})[0],
            401,
        )

        # 6b. Signed HS256 token with malformed/too-short 'jti' rejected
        bad_jti_token = jwt.encode(
            {
                "sub": str(self.user.id),
                "email": self.user.email,
                "role": self.user.role,
                "type": "access",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=15)).timestamp()),
                "jti": "abc",
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        self.assertEqual(
            _asgi_request("GET", "/api/findings", headers={"Authorization": f"Bearer {bad_jti_token}"})[0],
            401,
        )

    def test_7_8_login_rate_limiting_retry_after_and_expiry_reset(self):
        # 7. Exceed threshold (5 failed attempts -> 6th returns 429 + Retry-After)
        for _ in range(settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS):
            code, _, _ = _asgi_request(
                "POST",
                "/api/auth/demo-login",
                json_body={"email": self.user.email, "password": "BadPassword!1"},
            )
            self.assertEqual(code, 401)

        code_429, hdrs_429, raw_429 = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "BadPassword!2"},
        )
        self.assertEqual(code_429, 429)
        self.assertIn("retry-after", hdrs_429)
        self.assertGreaterEqual(int(hdrs_429["retry-after"]), 1)
        self.assertNotIn("BadPassword!2", raw_429.decode("utf-8"))

        db = self.SessionLocal()
        try:
            rl_audit = db.query(AuditLog).filter(AuditLog.action == "AUTH_LOGIN_RATE_LIMITED").first()
            self.assertIsNotNone(rl_audit)
            assert rl_audit is not None
            self.assertNotIn("BadPassword!2", rl_audit.metadata_json)
            self.assertIsNone(rl_audit.user_id)
        finally:
            db.close()

        # 8a. Sliding window expiry unblocks client after window elapses
        clear_login_rate_limits()
        with patch("app.core.rate_limit.time.monotonic", side_effect=[100.0, 100.1, 165.0]):
            record_failed_login_attempt(client_ip="127.0.0.1", principal=self.user.email, window_seconds=60)
            blocked_now, _ = check_login_rate_limit(
                client_ip="127.0.0.1", principal=self.user.email, max_attempts=1, window_seconds=60
            )
            self.assertTrue(blocked_now)
            blocked_after, retry_after = check_login_rate_limit(
                client_ip="127.0.0.1", principal=self.user.email, max_attempts=1, window_seconds=60
            )
            self.assertFalse(blocked_after)
            self.assertEqual(retry_after, 0)

        # 8b. Successful login resets failed-attempt bucket so legitimate user isn't locked out
        clear_login_rate_limits()
        for _ in range(settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS - 1):
            self.assertEqual(
                _asgi_request(
                    "POST",
                    "/api/auth/demo-login",
                    json_body={"email": self.user.email, "password": "BadPassword!3"},
                )[0],
                401,
            )
        self.assertEqual(
            _asgi_request(
                "POST",
                "/api/auth/demo-login",
                json_body={"email": self.user.email, "password": "TestPass123!"},
            )[0],
            200,
        )
        # After reset, user again has a full fresh window before throttling
        for _ in range(settings.AUTH_RATE_LIMIT_MAX_ATTEMPTS):
            self.assertEqual(
                _asgi_request(
                    "POST",
                    "/api/auth/demo-login",
                    json_body={"email": self.user.email, "password": "BadPassword!4"},
                )[0],
                401,
            )

    def test_9_10_oversized_and_invalid_login_inputs_rejected(self):
        # 9a. Oversized body with Content-Length -> 413
        huge_payload = {"email": self.user.email, "password": "A" * (settings.AUTH_MAX_REQUEST_BODY_BYTES + 1024)}
        c_big, hdrs_big, _ = _asgi_request("POST", "/api/auth/demo-login", json_body=huge_payload)
        self.assertEqual(c_big, 413)
        self.assertEqual(hdrs_big.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs_big.get("cache-control"), "no-store")

        # 9b. Oversized chunked body without Content-Length header -> 413
        raw_big = json.dumps(huge_payload).encode("utf-8")
        c_stream, hdrs_stream, _ = _raw_asgi_request_without_content_length("POST", "/api/auth/demo-login", raw_big)
        self.assertEqual(c_stream, 413)
        self.assertEqual(hdrs_stream.get("x-content-type-options"), "nosniff")

        # 10. Invalid / boundary inputs -> 422 without running PBKDF2
        invalid_cases = [
            {"email": "", "password": "ValidPassword1!"},
            {"email": "not-an-email", "password": "ValidPassword1!"},
            {"email": "a" * 255 + "@local", "password": "ValidPassword1!"},
            {"email": self.user.email, "password": ""},
            {"email": self.user.email, "password": "   "},
            {"email": self.user.email, "password": "P" * 257},
        ]
        for body in invalid_cases:
            c_val, _, _ = _asgi_request("POST", "/api/auth/demo-login", json_body=body)
            self.assertEqual(c_val, 422, f"Expected 422 for payload keys/lengths {len(body['email'])}/{len(body['password'])}")

    def test_11_12_security_headers_and_cors_preserved(self):
        # 11. Security headers on auth and non-auth routes
        c_health, hdrs_health, _ = _asgi_request("GET", "/api/health")
        self.assertEqual(c_health, 200)
        self.assertEqual(hdrs_health.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs_health.get("x-frame-options"), "DENY")
        self.assertEqual(hdrs_health.get("referrer-policy"), "strict-origin-when-cross-origin")
        self.assertIn("camera=()", hdrs_health.get("permissions-policy", ""))
        self.assertNotIn("cache-control", hdrs_health)

        c_login, hdrs_login, _ = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(c_login, 200)
        self.assertEqual(hdrs_login.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs_login.get("x-frame-options"), "DENY")
        self.assertEqual(hdrs_login.get("cache-control"), "no-store")
        self.assertEqual(hdrs_login.get("pragma"), "no-cache")

        # 12. CORS preflight preserved for allowed origins and rejected for untrusted origin
        for origin in ("http://127.0.0.1:5180", "http://localhost:5180"):
            st, hdrs, _ = _asgi_request(
                "OPTIONS",
                "/api/auth/demo-login",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type, authorization",
                },
            )
            self.assertEqual(st, 200)
            self.assertEqual(hdrs.get("access-control-allow-origin"), origin)
            self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")

        st_bad, hdrs_bad, _ = _asgi_request(
            "OPTIONS",
            "/api/auth/demo-login",
            headers={
                "Origin": "https://evil.example.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        self.assertEqual(st_bad, 400)
        self.assertIsNone(hdrs_bad.get("access-control-allow-origin"))

        # G7 explicitly excluded: API docs remain accessible
        self.assertEqual(_asgi_request("GET", "/api/openapi.json")[0], 200)

    def test_13_14_jwt_config_validation_rejects_unsupported_alg_and_bad_expiry(self):
        strong_key = "A" * 48

        # Valid HS256 works
        valid = Settings(JWT_SECRET_KEY=strong_key, JWT_ALGORITHM="HS256", ACCESS_TOKEN_EXPIRE_MINUTES=60)
        self.assertEqual(valid.JWT_ALGORITHM, "HS256")
        self.assertEqual(valid.ACCESS_TOKEN_EXPIRE_MINUTES, 60)

        # Unsupported algorithms rejected at startup/instantiation
        for bad_alg in ("none", "RS256", "ES256", "invalid"):
            with self.assertRaises(ValidationError):
                Settings(JWT_SECRET_KEY=strong_key, JWT_ALGORITHM=bad_alg)

        # Invalid token expiration bounds rejected
        for bad_exp in (0, -10, 1441, 10000):
            with self.assertRaises(ValidationError):
                Settings(JWT_SECRET_KEY=strong_key, ACCESS_TOKEN_EXPIRE_MINUTES=bad_exp)

        # Weak/placeholder secret protections preserved
        with self.assertRaises(ValidationError):
            Settings(JWT_SECRET_KEY="short-key")
        with self.assertRaises(ValidationError):
            Settings(JWT_SECRET_KEY="replace-with-a-cryptographically-random-secret-key")

    def test_15_timing_protection_and_uniform_failure_responses(self):
        calls: list[tuple[str, str]] = []
        real_verify = verify_password

        def _spy_verify(pw: str, stored: str) -> bool:
            calls.append((pw, stored))
            return real_verify(pw, stored)

        with patch("app.core.security.verify_password", side_effect=_spy_verify):
            c_unknown, _, raw_unknown = _asgi_request(
                "POST",
                "/api/auth/demo-login",
                json_body={"email": "unknown@cloudguard.local", "password": "SomePassword1!"},
            )
            c_inactive, _, raw_inactive = _asgi_request(
                "POST",
                "/api/auth/demo-login",
                json_body={"email": self.inactive_user.email, "password": "InactivePass123!"},
            )
            c_wrong, _, raw_wrong = _asgi_request(
                "POST",
                "/api/auth/demo-login",
                json_body={"email": self.user.email, "password": "WrongPassword1!"},
            )

        self.assertEqual(c_unknown, 401)
        self.assertEqual(c_inactive, 401)
        self.assertEqual(c_wrong, 401)
        self.assertEqual(raw_unknown, raw_inactive)
        self.assertEqual(raw_unknown, raw_wrong)
        # All 3 attempts executed full PBKDF2 verification (unknown & inactive via dummy hash)
        self.assertEqual(len(calls), 3)

    def test_16_p10_version_and_api_docs_toggle(self):
        # Default LOCAL_SIMULATION configuration serves v1.0.0 metadata and API docs
        self.assertEqual(settings.VERSION, "1.0.0")
        self.assertTrue(settings.ENABLE_API_DOCS)

        c_health, _, raw_health = _asgi_request("GET", "/api/health")
        self.assertEqual(c_health, 200)
        health_payload = json.loads(raw_health.decode("utf-8"))
        self.assertEqual(health_payload["version"], "1.0.0")
        self.assertEqual(health_payload["phase"], "LOCAL_SIMULATION (v1.0)")

        self.assertEqual(_asgi_request("GET", "/api/docs")[0], 200)
        self.assertEqual(_asgi_request("GET", "/api/openapi.json")[0], 200)

        # Authenticated settings overview preserves LOCAL_SIMULATION and reports v1.0 phase
        c_login, _, raw_login = _asgi_request(
            "POST",
            "/api/auth/demo-login",
            json_body={"email": self.user.email, "password": "TestPass123!"},
        )
        self.assertEqual(c_login, 200)
        token = json.loads(raw_login.decode("utf-8"))["access_token"]
        c_settings, _, raw_settings = _asgi_request(
            "GET",
            "/api/settings",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(c_settings, 200)
        settings_payload = json.loads(raw_settings.decode("utf-8"))
        self.assertEqual(settings_payload["environment_mode"], "LOCAL_SIMULATION")
        self.assertEqual(settings_payload["phase"], "CloudGuard v1.0 – Local Simulation Environment")

        # When ENABLE_API_DOCS=False, both /api/docs and /api/openapi.json are disabled
        docs_disabled_cfg = Settings(
            JWT_SECRET_KEY="B" * 48,
            ENABLE_API_DOCS=False,
        )
        disabled_app = create_application(docs_disabled_cfg)
        disabled_app.dependency_overrides[get_db] = app.dependency_overrides[get_db]

        def _call_disabled_app(path: str) -> int:
            scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": path,
                "raw_path": path.encode("ascii"),
                "query_string": b"",
                "headers": [],
                "client": ("127.0.0.1", 50002),
                "server": ("127.0.0.1", 8000),
            }
            status_code = 500

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message):
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]

            async def _run():
                await disabled_app(scope, receive, send)

            asyncio.run(_run())
            return status_code

        self.assertEqual(_call_disabled_app("/api/docs"), 404)
        self.assertEqual(_call_disabled_app("/api/openapi.json"), 404)
        self.assertEqual(_call_disabled_app("/api/health"), 200)


if __name__ == "__main__":
    unittest.main()
