from datetime import datetime, timezone
import json
import unittest

from app.core.security import create_access_token
from app.database.session import get_db
from app.main import app
from app.models import (
    AuditLog,
    CloudAccount,
    CloudResource,
    SecurityFinding,
)
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class SimulatedResourceConfigEditorTestCase(unittest.TestCase):
    def setUp(self):
        self.SessionFactory = _create_isolated_session_factory()
        self.db = self.SessionFactory()
        self.user, self.account, self.resources, self.seeded_finding = _seed_isolated_db(self.db)
        self.s3_resource = (
            self.db.query(CloudResource)
            .filter(CloudResource.resource_name == "bucket-vuln")
            .first()
        )
        self.iam_resource = (
            self.db.query(CloudResource)
            .filter(CloudResource.resource_name == "iam-user-vuln")
            .first()
        )
        assert self.s3_resource is not None and self.iam_resource is not None

        # Create a non-simulated AWS resource AND a simulated=False resource to verify rejection
        now = datetime.now(timezone.utc)
        aws_account = CloudAccount(
            account_name="Planned AWS Account",
            provider="AWS",
            account_identifier="aws-000000000000",
            environment_type="PRODUCTION",
            connection_status="NOT_CONFIGURED",
            region="us-east-1",
            created_at=now,
            updated_at=now,
        )
        self.db.add(aws_account)
        self.db.flush()

        self.aws_s3 = CloudResource(
            cloud_account_id=aws_account.id,
            resource_name="real-aws-bucket",
            resource_type="S3_BUCKET",
            resource_identifier="arn:aws:s3:::real-aws-bucket",
            region="us-east-1",
            environment="Production",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "simulated": False,
                "public_access_block": False,
                "acl": "public-read",
                "encryption": "NONE",
                "versioning": "Suspended",
                "server_access_logging": False,
            }),
        )
        self.local_non_sim_flag = CloudResource(
            cloud_account_id=self.account.id,
            resource_name="bucket-no-sim-flag",
            resource_type="S3_BUCKET",
            resource_identifier="sim:s3:::bucket-no-sim-flag",
            region="us-east-1",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({
                "public_access_block": False,
                "acl": "public-read",
            }),
        )
        self.db.add_all([self.aws_s3, self.local_non_sim_flag])
        self.db.commit()

        # Make seeded bucket-vuln explicitly carry simulated=True matching cg-sim-customer-exports-s3
        self.s3_resource.configuration_json = json.dumps({
            "simulated": True,
            "public_access_block": False,
            "acl": "public-read",
            "encryption": "NONE",
            "versioning": "Suspended",
            "server_access_logging": False,
        })
        self.db.commit()

        token, _ = create_access_token(
            user_id=self.user.id, email=self.user.email, role=self.user.role
        )
        self.headers = {"Authorization": f"Bearer {token}"}

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def _override_app_db(self):
        def _override():
            session = self.SessionFactory()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = _override

    def test_unauthorized_update_returns_401(self):
        self._override_app_db()
        st, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{self.s3_resource.id}/configuration",
            json_body={
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "acl": "private",
                    "encryption": "NONE",
                    "versioning": "Suspended",
                    "server_access_logging": False,
                }
            },
        )
        self.assertEqual(st, 401)

    def test_invalid_configurations_and_unsupported_types_rejected(self):
        self._override_app_db()

        invalid_payloads = [
            # Unsupported extra field
            {
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "acl": "private",
                    "encryption": "NONE",
                    "versioning": "Suspended",
                    "server_access_logging": False,
                    "unexpected_field": "hack",
                }
            },
            # Invalid ACL
            {
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "acl": "public-write",
                    "encryption": "NONE",
                    "versioning": "Suspended",
                    "server_access_logging": False,
                }
            },
            # Invalid encryption
            {
                "configuration": {
                    "simulated": True,
                    "public_access_block": True,
                    "acl": "private",
                    "encryption": "WEAK_ROT13",
                    "versioning": "Suspended",
                    "server_access_logging": False,
                }
            },
            # Non-boolean StrictBool string
            {
                "configuration": {
                    "simulated": True,
                    "public_access_block": "true",
                    "acl": "private",
                    "encryption": "AES256",
                    "versioning": "Enabled",
                    "server_access_logging": True,
                }
            },
        ]
        for payload in invalid_payloads:
            st, _, _ = _asgi_request(
                "POST",
                f"/api/resources/{self.s3_resource.id}/configuration",
                headers=self.headers,
                json_body=payload,
            )
            self.assertEqual(st, 422, f"Expected 422 for {payload}, got {st}")

        # Unsupported resource type (IAM_USER with simulated=True) -> 400
        self.iam_resource.configuration_json = json.dumps({
            "simulated": True,
            "mfa_enabled": False,
            "attached_policies": ["AdministratorAccess"],
            "access_key_age_days": 150,
        })
        self.db.commit()
        st, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{self.iam_resource.id}/configuration",
            headers=self.headers,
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
        self.assertEqual(st, 400)

    def test_real_or_non_simulated_resources_cannot_be_edited(self):
        self._override_app_db()
        valid_body = {
            "configuration": {
                "simulated": True,
                "public_access_block": True,
                "acl": "private",
                "encryption": "AES256",
                "versioning": "Enabled",
                "server_access_logging": True,
            }
        }
        # AWS provider resource -> 403
        st_aws, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{self.aws_s3.id}/configuration",
            headers=self.headers,
            json_body=valid_body,
        )
        self.assertEqual(st_aws, 403)

        # Missing simulated=True flag -> 403
        st_nosim, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{self.local_non_sim_flag.id}/configuration",
            headers=self.headers,
            json_body=valid_body,
        )
        self.assertEqual(st_nosim, 403)

    def test_end_to_end_edit_audit_persist_and_sto_001_resolution(self):
        self._override_app_db()

        # 1. Run initial assessment -> STO-001..004 + LOG-001 or S3 findings generated
        st_run1, _, raw_run1 = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.headers, json_body={}
        )
        self.assertEqual(st_run1, 200)
        sto1_before = (
            self.db.query(SecurityFinding)
            .filter(
                SecurityFinding.resource_id == self.s3_resource.id,
                SecurityFinding.source == "ENGINE",
                SecurityFinding.rule_id == "STO-001",
            )
            .first()
        )
        self.assertIsNotNone(sto1_before)
        assert sto1_before is not None
        self.assertEqual(sto1_before.status, "OPEN")
        original_sto1_code = sto1_before.finding_code

        # 2. Fix ONLY public access block & ACL via editor (leaving encryption=NONE, versioning=Suspended, logging=False)
        updated_payload = {
            "configuration": {
                "simulated": True,
                "public_access_block": True,
                "acl": "private",
                "encryption": "NONE",
                "versioning": "Suspended",
                "server_access_logging": False,
            }
        }
        st_edit, _, raw_edit = _asgi_request(
            "POST",
            f"/api/resources/{self.s3_resource.id}/configuration",
            headers=self.headers,
            json_body=updated_payload,
        )
        self.assertEqual(st_edit, 200)
        edit_body = json.loads(raw_edit)
        self.assertTrue(edit_body["configuration"]["public_access_block"])
        self.assertEqual(edit_body["configuration"]["acl"], "private")
        self.assertEqual(edit_body["resource_name"], "bucket-vuln")

        # 3. Verify persistence via fresh GET /api/resources/{id}
        st_get, _, raw_get = _asgi_request(
            "GET", f"/api/resources/{self.s3_resource.id}", headers=self.headers
        )
        self.assertEqual(st_get, 200)
        get_body = json.loads(raw_get)
        self.assertTrue(get_body["configuration"]["public_access_block"])
        self.assertEqual(get_body["configuration"]["acl"], "private")

        # 4. Verify STO-001 is STILL OPEN before running re-assessment (must NOT resolve on save!)
        self.db.expire_all()
        sto1_mid = (
            self.db.query(SecurityFinding)
            .filter(SecurityFinding.id == sto1_before.id)
            .first()
        )
        assert sto1_mid is not None
        self.assertEqual(sto1_mid.status, "OPEN")

        # 5. Verify audit log entry SIMULATED_RESOURCE_CONFIGURATION_UPDATED
        audit = (
            self.db.query(AuditLog)
            .filter(AuditLog.action == "SIMULATED_RESOURCE_CONFIGURATION_UPDATED")
            .order_by(AuditLog.id.desc())
            .first()
        )
        self.assertIsNotNone(audit)
        assert audit is not None
        self.assertEqual(audit.user_id, self.user.id)
        self.assertIn("bucket-vuln", audit.entity_id)
        meta = json.loads(audit.metadata_json)
        self.assertFalse(meta["previous_configuration"]["public_access_block"])
        self.assertTrue(meta["updated_configuration"]["public_access_block"])
        self.assertEqual(meta["updated_configuration"]["acl"], "private")

        # 6. Run re-assessment -> STO-001 becomes RESOLVED; STO-002..004 & SEEDED remain OPEN!
        st_run2, _, raw_run2 = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.headers, json_body={}
        )
        self.assertEqual(st_run2, 200)
        run2 = json.loads(raw_run2)
        self.assertEqual(run2["resolved_findings_count"], 1)

        self.db.expire_all()
        sto1_after = (
            self.db.query(SecurityFinding)
            .filter(SecurityFinding.id == sto1_before.id)
            .first()
        )
        assert sto1_after is not None
        self.assertEqual(sto1_after.finding_code, original_sto1_code)
        self.assertEqual(sto1_after.status, "RESOLVED")
        self.assertIsNotNone(sto1_after.resolved_at)

        # Other S3 findings (STO-002, STO-003, STO-004) remain OPEN
        for still_open_rule in ("STO-002", "STO-003", "STO-004"):
            f = (
                self.db.query(SecurityFinding)
                .filter(
                    SecurityFinding.resource_id == self.s3_resource.id,
                    SecurityFinding.source == "ENGINE",
                    SecurityFinding.rule_id == still_open_rule,
                )
                .first()
            )
            self.assertIsNotNone(f)
            assert f is not None
            self.assertEqual(f.status, "OPEN")

        # SEEDED finding remains completely untouched
        seeded_after = (
            self.db.query(SecurityFinding)
            .filter(SecurityFinding.id == self.seeded_finding.id)
            .first()
        )
        assert seeded_after is not None
        self.assertEqual(seeded_after.status, "OPEN")
        self.assertIsNone(seeded_after.resolved_at)


if __name__ == "__main__":
    unittest.main()
