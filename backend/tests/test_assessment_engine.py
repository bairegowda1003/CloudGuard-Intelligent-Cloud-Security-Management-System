import asyncio
from datetime import datetime, timezone
import json
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models import (
    AuditLog,
    CloudAccount,
    CloudResource,
    ScanFindingEvent,
    ScanRun,
    SecurityFinding,
    User,
)
from app.services.assessment_service import run_simulated_assessment


def _asgi_request(
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    json_body: dict | None = None,
) -> tuple[int, dict[str, str], bytes]:
    raw_path, _, query_str = path.partition("?")
    body_bytes = json.dumps(json_body).encode("utf-8") if json_body is not None else b""
    req_headers: list[tuple[bytes, bytes]] = []
    for k, v in (headers or {}).items():
        req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))
    if json_body is not None:
        req_headers.append((b"content-type", b"application/json"))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": raw_path,
        "raw_path": raw_path.encode("ascii"),
        "query_string": query_str.encode("ascii"),
        "headers": req_headers,
        "client": ("127.0.0.1", 50000),
        "server": ("127.0.0.1", 8000),
    }

    sent_body = False
    status_code = 500
    resp_headers: dict[str, str] = {}
    resp_chunks: list[bytes] = []

    async def receive():
        nonlocal sent_body
        if not sent_body:
            sent_body = True
            return {"type": "http.request", "body": body_bytes, "more_body": False}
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


def _create_isolated_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def _seed_isolated_db(db):
    now = datetime.now(timezone.utc)
    user = User(
        full_name="Test Admin",
        email="testadmin@cloudguard.local",
        password_hash=hash_password("TestPass123!"),
        role="SECURITY_ADMIN",
        is_active=True,
        created_at=now,
    )
    db.add(user)
    db.flush()

    account = CloudAccount(
        account_name="Local Sim Test",
        provider="LOCAL_SIMULATION",
        account_identifier="sim-test-account",
        environment_type="DEMONSTRATION",
        connection_status="NOT_CONFIGURED",
        region="us-east-1",
        created_at=now,
        updated_at=now,
    )
    db.add(account)
    db.flush()

    resources = [
        CloudResource(
            cloud_account_id=account.id,
            resource_name="bucket-vuln",
            resource_type="S3_BUCKET",
            resource_identifier="sim:s3:::bucket-vuln",
            region="us-east-1",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "public_access_block": False,
                "encryption": "NONE",
                "versioning": "Suspended",
                "server_access_logging": False,
                "audit_logging_enabled": False,
            }),
        ),
        CloudResource(
            cloud_account_id=account.id,
            resource_name="iam-user-vuln",
            resource_type="IAM_USER",
            resource_identifier="sim:iam:::user/vuln",
            region="global",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "mfa_enabled": False,
                "attached_policies": ["AdministratorAccess"],
                "access_key_age_days": 150,
            }),
        ),
        CloudResource(
            cloud_account_id=account.id,
            resource_name="iam-policy-vuln",
            resource_type="IAM_POLICY",
            resource_identifier="sim:iam:::policy/vuln",
            region="global",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "statement_effect": "Allow",
                "actions": ["*"],
                "resources": ["*"],
            }),
        ),
        CloudResource(
            cloud_account_id=account.id,
            resource_name="ec2-vuln",
            resource_type="EC2_INSTANCE",
            resource_identifier="sim-i-vuln",
            region="us-east-1",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "imdsv2_required": False,
                "ebs_encrypted": False,
                "detailed_monitoring": False,
            }),
        ),
        CloudResource(
            cloud_account_id=account.id,
            resource_name="sg-vuln",
            resource_type="SECURITY_GROUP",
            resource_identifier="sim-sg-vuln",
            region="us-east-1",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "ingress_rules": [
                    {"protocol": "tcp", "port": 22, "cidr": "0.0.0.0/0"},
                    {"protocol": "tcp", "port": 3389, "cidr": "::/0"},
                    {"protocol": "tcp", "port": "8000-9000", "cidr": "0.0.0.0/0"},
                ]
            }),
        ),
        CloudResource(
            cloud_account_id=account.id,
            resource_name="sg-private-secure",
            resource_type="SECURITY_GROUP",
            resource_identifier="sim-sg-private",
            region="us-east-1",
            environment="Simulation",
            security_status="SECURE",
            configuration_json=json.dumps({
                "ingress_rules": [
                    {"protocol": "tcp", "port": 22, "cidr": "10.0.0.0/8"},
                    {"protocol": "tcp", "port": 443, "cidr": "192.168.10.0/24"},
                ]
            }),
        ),
    ]
    db.add_all(resources)
    db.flush()

    seeded_scan = ScanRun(
        cloud_account_id=account.id,
        scan_name="SIM-BASELINE-001",
        scan_type="Seeded Snapshot",
        scan_source="SEEDED",
        scan_status="COMPLETED",
        total_resources=6,
        total_findings=1,
        critical_findings=1,
        started_at=now,
        completed_at=now,
    )
    db.add(seeded_scan)
    db.flush()

    seeded_finding = SecurityFinding(
        scan_run_id=seeded_scan.id,
        resource_id=resources[0].id,
        finding_code="CG-SIM-SEED-001",
        source="SEEDED",
        rule_id=None,
        title="Existing seeded finding",
        description="Seeded sample record.",
        category="Storage Security",
        severity="CRITICAL",
        risk_score=9.9,
        status="OPEN",
        evidence_json="{}",
        recommendation="Seeded recommendation",
        detected_at=now,
    )
    db.add(seeded_finding)
    db.commit()
    return user, account, resources, seeded_finding


class AssessmentEngineWorkflowTestCase(unittest.TestCase):
    def setUp(self):
        self.SessionFactory = _create_isolated_session_factory()
        self.db = self.SessionFactory()
        self.user, self.account, self.resources, self.seeded_finding = _seed_isolated_db(self.db)

    def tearDown(self):
        self.db.close()

    def test_assessment_deduplication_auto_resolution_and_seeded_preservation(self):
        # First full assessment run across all 5 resource categories (6 resources)
        scan1 = run_simulated_assessment(self.db, current_user=self.user)
        self.assertEqual(scan1.scan_status, "COMPLETED")
        self.assertEqual(scan1.scan_source, "ASSESSMENT_ENGINE")
        self.assertEqual(scan1.total_resources, 6)
        # Expected detections: bucket-vuln (5: STO-001..004 + LOG-001), iam-user-vuln (3),
        # iam-policy-vuln (1), ec2-vuln (3), sg-vuln (3), sg-private-secure (0) => 15 ENGINE findings
        self.assertEqual(scan1.total_findings, 15)
        self.assertEqual(scan1.new_findings_count, 15)
        self.assertEqual(scan1.updated_findings_count, 0)
        self.assertEqual(scan1.resolved_findings_count, 0)

        # Second repeated run must NOT duplicate findings
        scan2 = run_simulated_assessment(self.db, current_user=self.user)
        self.assertEqual(scan2.total_findings, 15)
        self.assertEqual(scan2.new_findings_count, 0)
        self.assertEqual(scan2.updated_findings_count, 15)
        self.assertEqual(scan2.resolved_findings_count, 0)

        engine_count = self.db.query(SecurityFinding).filter(SecurityFinding.source == "ENGINE").count()
        self.assertEqual(engine_count, 15)

        # Remediate S3 bucket configuration cleanly and run assessment again
        s3_res = self.db.query(CloudResource).filter(CloudResource.resource_name == "bucket-vuln").first()
        assert s3_res is not None
        s3_res.configuration_json = json.dumps({
            "public_access_block": True,
            "encryption": "SSE-KMS",
            "versioning": "Enabled",
            "server_access_logging": True,
            "audit_logging_enabled": True,
        })
        self.db.commit()

        scan3 = run_simulated_assessment(self.db, current_user=self.user)
        self.assertEqual(scan3.total_findings, 10)
        self.assertEqual(scan3.resolved_findings_count, 5)
        self.assertEqual(s3_res.security_status, "SECURE")

        # Seeded finding remains completely untouched!
        seeded_reloaded = self.db.query(SecurityFinding).filter(SecurityFinding.id == self.seeded_finding.id).first()
        assert seeded_reloaded is not None
        self.assertEqual(seeded_reloaded.source, "SEEDED")
        self.assertEqual(seeded_reloaded.status, "OPEN")
        self.assertIsNone(seeded_reloaded.resolved_at)

        # Audit logs recorded every completed assessment
        audit_actions = [a.action for a in self.db.query(AuditLog).all()]
        self.assertEqual(audit_actions.count("ASSESSMENT_SCAN_COMPLETED"), 3)

    def test_failed_scan_records_failed_status_and_audit(self):
        with patch("app.services.assessment_service.normalize_resource_configuration", side_effect=RuntimeError("Simulated normalizer failure")):
            with self.assertRaises(RuntimeError):
                run_simulated_assessment(self.db, current_user=self.user)

        failed_scan = self.db.query(ScanRun).filter(ScanRun.scan_source == "ASSESSMENT_ENGINE").first()
        self.assertIsNotNone(failed_scan)
        assert failed_scan is not None
        self.assertEqual(failed_scan.scan_status, "FAILED")
        self.assertIn("Simulated normalizer failure", failed_scan.error_message or "")

        failed_audit = self.db.query(AuditLog).filter(AuditLog.action == "ASSESSMENT_SCAN_FAILED").first()
        self.assertIsNotNone(failed_audit)

    def test_api_endpoints_auth_and_cors_preserved(self):
        def _override_db():
            db = self.SessionFactory()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = _override_db
        try:
            # Unauthenticated requests must return 401
            self.assertEqual(_asgi_request("POST", "/api/scans/assessment")[0], 401)
            self.assertEqual(_asgi_request("GET", "/api/assessment/rules")[0], 401)
            self.assertEqual(_asgi_request("GET", "/api/assessment/summary")[0], 401)
            self.assertEqual(_asgi_request("GET", "/api/scans/1/findings")[0], 401)

            token, _ = create_access_token(
                user_id=self.user.id, email=self.user.email, role=self.user.role
            )
            headers = {"Authorization": f"Bearer {token}"}

            st, _, raw = _asgi_request("GET", "/api/assessment/rules", headers=headers)
            self.assertEqual(st, 200)
            self.assertEqual(json.loads(raw)["total_rules"], 15)

            st, _, raw = _asgi_request("POST", "/api/scans/assessment", headers=headers, json_body={})
            self.assertEqual(st, 200)
            scan_data = json.loads(raw)
            self.assertEqual(scan_data["total_findings"], 15)
            self.assertEqual(scan_data["environment_notice"], "LOCAL_SIMULATION – NO LIVE CLOUD CONNECTION")

            st, _, raw = _asgi_request("GET", f"/api/scans/{scan_data['id']}/findings", headers=headers)
            self.assertEqual(st, 200)
            self.assertEqual(len(json.loads(raw)), 15)

            st, _, raw = _asgi_request("GET", "/api/assessment/summary", headers=headers)
            self.assertEqual(st, 200)
            self.assertEqual(json.loads(raw)["engine_open_findings"], 15)

            # Filter findings by source=ENGINE and rule_id=IAM-001
            st, _, raw = _asgi_request("GET", "/api/findings?source=ENGINE&rule_id=IAM-001", headers=headers)
            self.assertEqual(st, 200)
            self.assertEqual(json.loads(raw)["total"], 1)

            # Preserve P1 CORS
            st, hdrs, _ = _asgi_request(
                "OPTIONS",
                "/api/scans/assessment",
                headers={
                    "Origin": "http://127.0.0.1:5180",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "authorization, content-type",
                },
            )
            self.assertEqual(st, 200)
            self.assertEqual(hdrs.get("access-control-allow-origin"), "http://127.0.0.1:5180")
        finally:
            app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
