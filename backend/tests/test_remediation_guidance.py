import json
import unittest

from app.core.security import create_access_token
from app.database.session import get_db
from app.engine.rules import get_all_rules
from app.main import app
from app.models import AuditLog, CloudResource, RemediationAction, SecurityFinding
from app.services.remediation_guidance_service import build_finding_guidance
from tests.test_assessment_engine import (
    _asgi_request,
    _create_isolated_session_factory,
    _seed_isolated_db,
)


class RemediationGuidanceTests(unittest.TestCase):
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

    def test_all_15_rules_produce_complete_guidance_without_invented_values(self):
        all_rules = get_all_rules()
        self.assertEqual(len(all_rules), 15)

        res_missing = CloudResource(
            id=999,
            cloud_account_id=1,
            resource_name="empty-sim-res",
            resource_type="EC2_INSTANCE",
            resource_identifier="sim:empty",
            region="us-east-1",
            environment="Simulation",
            security_status="NOT_ASSESSED",
            configuration_json="{}",
        )

        for rule in all_rules:
            f = SecurityFinding(
                id=1,
                scan_run_id=1,
                resource_id=res_missing.id,
                finding_code=f"TEST-{rule.rule_id}",
                source="ENGINE",
                rule_id=rule.rule_id,
                title=rule.rule_name,
                description=rule.description,
                category=rule.category,
                severity=rule.severity,
                priority="P2",
                priority_rank=2,
                risk_score=rule.risk_score,
                status="OPEN",
                evidence_json="{}",
                recommendation=rule.recommendation,
            )
            f.resource = res_missing
            guidance = build_finding_guidance(f)

            self.assertEqual(guidance["rule_id"], rule.rule_id)
            self.assertTrue(len(guidance["why_it_matters"]) > 15)
            self.assertTrue(len(guidance["security_impact"]) > 10)
            self.assertGreaterEqual(len(guidance["steps"]), 2)
            self.assertTrue(len(guidance["operational_impact"]) > 10)
            self.assertTrue(len(guidance["expected_outcome"]) > 10)
            self.assertIn("LOCAL_SIMULATION", guidance["simulation_notice"])
            self.assertGreaterEqual(len(guidance["related_compliance_controls"]), 1)
            # Missing config must be reported honestly as Not Available / Not Assessed
            cur_str = json.dumps(guidance["current_configuration"])
            self.assertIn("Not Available", cur_str)

        # LOG-001 with simulated config lacking audit_logging_enabled -> explicit Not Assessed
        res_s3 = CloudResource(
            id=998,
            cloud_account_id=1,
            resource_name="sim-bucket",
            resource_type="S3_BUCKET",
            resource_identifier="sim:s3:::sim-bucket",
            region="us-east-1",
            environment="Simulation",
            security_status="MISCONFIGURED",
            configuration_json=json.dumps({"simulated": True, "encryption": "NONE"}),
        )
        f_log = SecurityFinding(
            id=2,
            scan_run_id=1,
            resource_id=998,
            finding_code="TEST-LOG-001",
            source="ENGINE",
            rule_id="LOG-001",
            title="Logging",
            description="desc",
            category="Logging & Monitoring",
            severity="HIGH",
            priority="P2",
            priority_rank=2,
            risk_score=7.2,
            status="OPEN",
            evidence_json="{}",
            recommendation="Enable audit logging",
        )
        f_log.resource = res_s3
        g_log = build_finding_guidance(f_log)
        self.assertIn("Not Assessed", str(g_log["current_configuration"]["audit_logging_enabled"]))

        # Seeded finding fallback without rule_id
        self.seeded_finding.resource = res_s3
        g_seed = build_finding_guidance(self.seeded_finding)
        self.assertIsNone(g_seed["rule_id"])
        self.assertEqual(g_seed["can_edit_simulated_config"], True)
        self.assertEqual(g_seed["current_configuration"]["encryption"], "NONE")

    def test_propose_requires_auth_and_checks_missing_finding(self):
        code, _, _ = _asgi_request(
            "POST", "/api/remediations/propose", json_body={"finding_id": 1}
        )
        self.assertEqual(code, 401)

        code, _, _ = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": 999999},
        )
        self.assertEqual(code, 404)

    def test_propose_duplicate_409_approval_rejection_apply_and_safety(self):
        # Generate ENGINE findings
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        code, _, raw_list = _asgi_request(
            "GET", "/api/findings?source=ENGINE&page_size=20", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        engine_items = json.loads(raw_list)["items"]
        self.assertGreaterEqual(len(engine_items), 2)

        f1 = engine_items[0]
        f2 = engine_items[1]

        # Inspect finding detail includes structured guidance
        code, _, f1_detail_raw = _asgi_request(
            "GET", f"/api/findings/{f1['id']}", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        f1_detail = json.loads(f1_detail_raw)
        self.assertIsNotNone(f1_detail["guidance"])
        self.assertIn("why_it_matters", f1_detail["guidance"])

        # Snapshot target resource configuration prior to proposal
        db = self.SessionLocal()
        try:
            res_before = (
                db.query(CloudResource)
                .filter(CloudResource.id == f1["resource_id"])
                .first()
                .configuration_json
            )
        finally:
            db.close()

        # 1. Propose remediation -> PENDING + AuditLog
        code, _, prop_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": f1["id"], "note": "Schedule P1 remediation review"},
        )
        self.assertEqual(code, 200)
        prop = json.loads(prop_raw)
        self.assertEqual(prop["approval_status"], "PENDING")
        self.assertEqual(prop["execution_status"], "NOT_EXECUTED")
        self.assertEqual(prop["finding_source"], "ENGINE")
        self.assertEqual(prop["rule_id"], f1["rule_id"])
        self.assertIsNotNone(prop["guidance"])

        # 2. Duplicate pending proposal -> 409 Conflict
        code, _, dup_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": f1["id"]},
        )
        self.assertEqual(code, 409)

        # 3. Approve + Simulated Apply -> resource config & finding OPEN remain unchanged!
        code, _, app_raw = _asgi_request(
            "POST",
            f"/api/remediations/{prop['id']}/decision",
            headers=self.auth_headers,
            json_body={"decision": "APPROVED", "comment": "Approved by admin"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(app_raw)["approval_status"], "APPROVED")

        code, _, sim_raw = _asgi_request(
            "POST",
            f"/api/remediations/{prop['id']}/apply-simulation",
            headers=self.auth_headers,
            json_body={"confirm_simulation": True, "note": "Recorded simulation apply"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(sim_raw)["execution_status"], "SUCCESS")

        db = self.SessionLocal()
        try:
            res_after = (
                db.query(CloudResource)
                .filter(CloudResource.id == f1["resource_id"])
                .first()
                .configuration_json
            )
            finding_after = (
                db.query(SecurityFinding)
                .filter(SecurityFinding.id == f1["id"])
                .first()
            )
            self.assertEqual(res_before, res_after)
            self.assertEqual(finding_after.status, "OPEN")
        finally:
            db.close()

        # 4. Propose + Reject workflow on second finding -> REJECTED + AuditLog
        code, _, prop2_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": f2["id"]},
        )
        self.assertEqual(code, 200)
        prop2 = json.loads(prop2_raw)

        code, _, rej_raw = _asgi_request(
            "POST",
            f"/api/remediations/{prop2['id']}/decision",
            headers=self.auth_headers,
            json_body={"decision": "REJECTED", "comment": "Deferred window"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(rej_raw)["approval_status"], "REJECTED")

        # Cannot replay decision on already rejected item
        code, _, _ = _asgi_request(
            "POST",
            f"/api/remediations/{prop2['id']}/decision",
            headers=self.auth_headers,
            json_body={"decision": "APPROVED"},
        )
        self.assertEqual(code, 409)

        # Verify all 4 AuditLog action types recorded
        db = self.SessionLocal()
        try:
            actions = [
                a.action
                for a in db.query(AuditLog)
                .filter(AuditLog.entity_type == "REMEDIATION_ACTION")
                .all()
            ]
            self.assertEqual(actions.count("REMEDIATION_PROPOSED_SIMULATED"), 2)
            self.assertIn("REMEDIATION_APPROVED_SIMULATED", actions)
            self.assertIn("REMEDIATION_REJECTED_SIMULATED", actions)
            self.assertIn("REMEDIATION_SIMULATION_APPLIED", actions)
        finally:
            db.close()

    def test_resolved_and_accepted_risk_findings_block_proposals_and_preserve_evidence(self):
        # 1. Run assessment -> detect STO-001 on vulnerable bucket-vuln (resources[0])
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

        # Locate STO-001 finding + capture original detection evidence
        code, _, raw_sto = _asgi_request(
            "GET", "/api/findings?source=ENGINE&rule_id=STO-001", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        sto_finding = json.loads(raw_sto)["items"][0]
        sto_id = sto_finding["id"]

        code, _, det_before_raw = _asgi_request(
            "GET", f"/api/findings/{sto_id}", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        original_evidence = json.loads(det_before_raw)["evidence"]
        self.assertFalse(original_evidence.get("public_access_blocked"))

        # Create a pre-resolution PENDING proposal to test legacy REM-007 guard once resolved
        code, _, pre_prop_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": sto_id},
        )
        self.assertEqual(code, 200)
        pre_prop_id = json.loads(pre_prop_raw)["id"]

        # 2. Harden S3 bucket -> re-assess so STO-001 becomes RESOLVED
        code, _, _ = _asgi_request(
            "POST",
            f"/api/resources/{self.resources[0].id}/configuration",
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
        code, _, _ = _asgi_request(
            "POST", "/api/scans/assessment", headers=self.auth_headers, json_body={}
        )
        self.assertEqual(code, 200)

        # Verify finding is RESOLVED, historical evidence unchanged, and guidance shows Already Compliant
        code, _, det_after_raw = _asgi_request(
            "GET", f"/api/findings/{sto_id}", headers=self.auth_headers
        )
        self.assertEqual(code, 200)
        det_after = json.loads(det_after_raw)
        self.assertEqual(det_after["status"], "RESOLVED")
        self.assertEqual(det_after["evidence"], original_evidence)
        self.assertTrue(det_after["guidance"]["is_already_compliant"])

        # Snapshot counts before rejected proposal attempts
        db = self.SessionLocal()
        try:
            rem_count_before = db.query(RemediationAction).count()
            audit_count_before = db.query(AuditLog).count()
        finally:
            db.close()

        # 3. Proposing on RESOLVED finding -> 409, no remediation row, no audit event
        code, _, err_res_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": sto_id},
        )
        self.assertEqual(code, 409)
        self.assertIn("RESOLVED", json.loads(err_res_raw)["detail"])

        # Approving existing pre-resolution proposal linked to RESOLVED finding -> 409
        code, _, _ = _asgi_request(
            "POST",
            f"/api/remediations/{pre_prop_id}/decision",
            headers=self.auth_headers,
            json_body={"decision": "APPROVED"},
        )
        self.assertEqual(code, 409)

        # 4. ACCEPTED_RISK finding -> 409, no remediation row, no audit event
        db = self.SessionLocal()
        try:
            other_open = (
                db.query(SecurityFinding)
                .filter(
                    SecurityFinding.source == "ENGINE",
                    SecurityFinding.status == "OPEN",
                )
                .first()
            )
            self.assertIsNotNone(other_open)
            other_open.status = "ACCEPTED_RISK"
            acc_id = other_open.id
            db.commit()
        finally:
            db.close()

        code, _, err_acc_raw = _asgi_request(
            "POST",
            "/api/remediations/propose",
            headers=self.auth_headers,
            json_body={"finding_id": acc_id},
        )
        self.assertEqual(code, 409)
        self.assertIn("ACCEPTED RISK", json.loads(err_acc_raw)["detail"])

        db = self.SessionLocal()
        try:
            self.assertEqual(db.query(RemediationAction).count(), rem_count_before)
            self.assertEqual(db.query(AuditLog).count(), audit_count_before)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
