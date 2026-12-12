import json
import unittest

from app.engine.normalizer import normalize_resource_configuration
from app.engine.rules import get_all_rules, get_rule_by_id


class AssessmentRulesTestCase(unittest.TestCase):
    def _eval(self, rule_id: str, rtype: str, config: dict | str | None):
        raw_str = config if isinstance(config, str) or config is None else json.dumps(config)
        norm = normalize_resource_configuration(
            resource_id=101,
            resource_name="test-resource",
            resource_type=rtype,
            resource_identifier=f"sim:test:{rtype.lower()}",
            region="us-east-1",
            environment="Simulation",
            configuration_json=raw_str,
        )
        rule = get_rule_by_id(rule_id)
        self.assertIsNotNone(rule, f"Rule {rule_id} must exist in registry")
        assert rule is not None
        return rule, rule.evaluator(norm)

    def test_all_15_rules_registered_and_enabled(self):
        rules = get_all_rules()
        expected = {
            "IAM-001", "IAM-002", "IAM-003", "IAM-004",
            "STO-001", "STO-002", "STO-003", "STO-004",
            "NET-001", "NET-002", "NET-003",
            "CMP-001", "CMP-002", "CMP-003",
            "LOG-001",
        }
        self.assertEqual({r.rule_id for r in rules}, expected)
        self.assertTrue(all(r.enabled for r in rules))

    def test_iam_001_wildcard_admin_policy(self):
        rule, fail_res = self._eval(
            "IAM-001",
            "IAM_POLICY",
            {"statement_effect": "Allow", "actions": ["*"], "resources": ["*"]},
        )
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "CRITICAL")
        self.assertEqual(fail_res.evidence["rule_id"], "IAM-001")
        self.assertTrue(bool(fail_res.recommendation))

        _, pass_res = self._eval(
            "IAM-001",
            "IAM_POLICY",
            {
                "policy_document": {
                    "Statement": [
                        {"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": ["arn:aws:s3:::b/*"]}
                    ]
                }
            },
        )
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("IAM-001", "IAM_POLICY", {"description": "incomplete"})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_iam_002_user_mfa(self):
        _, fail_res = self._eval("IAM-002", "IAM_USER", {"mfa_enabled": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")
        self.assertFalse(fail_res.evidence["mfa_enabled"])

        _, pass_res = self._eval("IAM-002", "IAM_USER", {"mfa_enabled": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("IAM-002", "IAM_USER", {"mfa_enabled": "yes"})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_iam_003_excessive_permissions(self):
        _, fail_res = self._eval(
            "IAM-003", "IAM_USER", {"attached_policies": ["AdministratorAccess"]}
        )
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")
        self.assertIn("AdministratorAccess", fail_res.evidence["excessive_permissions"])

        _, pass_res = self._eval(
            "IAM-003", "IAM_USER", {"permissions": ["ReadOnlyAccess"]}
        )
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("IAM-003", "IAM_USER", {"mfa_enabled": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_iam_004_access_key_age(self):
        _, fail_res = self._eval("IAM-004", "IAM_USER", {"access_key_age_days": 120})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")
        self.assertEqual(fail_res.evidence["access_key_age_days"], 120)

        _, pass_res = self._eval("IAM-004", "IAM_USER", {"access_key_age_days": 30})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("IAM-004", "IAM_USER", {"access_key_age_days": -5})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_sto_001_public_bucket(self):
        _, fail_res = self._eval(
            "STO-001", "S3_BUCKET", {"public_access_blocked": False, "acl": "public-read"}
        )
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "CRITICAL")
        self.assertFalse(fail_res.evidence["public_access_blocked"])

        _, pass_res = self._eval(
            "STO-001", "S3_BUCKET", {"public_access_blocked": True, "acl": "private"}
        )
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("STO-001", "S3_BUCKET", {"region": "us-east-1"})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_sto_002_bucket_encryption(self):
        _, fail_res = self._eval("STO-002", "S3_BUCKET", {"encryption": "NONE"})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")

        _, pass_res = self._eval("STO-002", "S3_BUCKET", {"encryption_enabled": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("STO-002", "S3_BUCKET", "{invalid json")
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_sto_003_bucket_versioning(self):
        _, fail_res = self._eval("STO-003", "S3_BUCKET", {"versioning": "Suspended"})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "LOW")

        _, pass_res = self._eval("STO-003", "S3_BUCKET", {"versioning": "Enabled"})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("STO-003", "S3_BUCKET", None)
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_sto_004_bucket_access_logging(self):
        _, fail_res = self._eval("STO-004", "S3_BUCKET", {"access_logging_enabled": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "MEDIUM")

        _, pass_res = self._eval("STO-004", "S3_BUCKET", {"server_access_logging": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("STO-004", "S3_BUCKET", {"public_access_blocked": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_net_001_public_ssh_vs_private_and_ipv6(self):
        _, fail_v4 = self._eval(
            "NET-001",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": 22, "cidr": "0.0.0.0/0"}]},
        )
        self.assertEqual(fail_v4.status, "FAIL")
        self.assertEqual(fail_v4.severity, "CRITICAL")

        _, fail_v6 = self._eval(
            "NET-001",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": "20-25", "source_cidr": "::/0"}]},
        )
        self.assertEqual(fail_v6.status, "FAIL")

        _, pass_private = self._eval(
            "NET-001",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": 22, "cidr": "10.0.0.0/8"}]},
        )
        self.assertEqual(pass_private.status, "PASS")

        _, miss_res = self._eval(
            "NET-001",
            "SECURITY_GROUP",
            {"inbound_rules": "malformed"},
        )
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_net_002_public_rdp_vs_private(self):
        _, fail_res = self._eval(
            "NET-002",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": 3389, "cidr": "0.0.0.0/0"}]},
        )
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "CRITICAL")

        _, pass_private = self._eval(
            "NET-002",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": 3389, "cidr": "192.168.1.0/24"}]},
        )
        self.assertEqual(pass_private.status, "PASS")

        _, miss_res = self._eval("NET-002", "SECURITY_GROUP", {})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_net_003_broad_ports_vs_internal(self):
        _, fail_res = self._eval(
            "NET-003",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": "8000-9090", "cidr": "0.0.0.0/0"}]},
        )
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")

        _, pass_internal = self._eval(
            "NET-003",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": "8000-9090", "cidr": "172.16.0.0/12"}]},
        )
        self.assertEqual(pass_internal.status, "PASS")

        _, miss_res = self._eval(
            "NET-003",
            "SECURITY_GROUP",
            {"inbound_rules": [{"protocol": "tcp", "port": "bad-port", "cidr": "0.0.0.0/0"}]},
        )
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_cmp_001_imdsv2(self):
        _, fail_res = self._eval("CMP-001", "EC2_INSTANCE", {"imdsv2_required": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "MEDIUM")

        _, pass_res = self._eval("CMP-001", "EC2_INSTANCE", {"imdsv2_required": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("CMP-001", "EC2_INSTANCE", {"ebs_encrypted": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_cmp_002_ebs_encryption(self):
        _, fail_res = self._eval("CMP-002", "EC2_INSTANCE", {"ebs_encryption_enabled": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "MEDIUM")

        _, pass_res = self._eval("CMP-002", "EC2_INSTANCE", {"ebs_encrypted": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("CMP-002", "EC2_INSTANCE", {"imdsv2_required": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_cmp_003_detailed_monitoring(self):
        _, fail_res = self._eval("CMP-003", "EC2_INSTANCE", {"detailed_monitoring_enabled": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "LOW")

        _, pass_res = self._eval("CMP-003", "EC2_INSTANCE", {"detailed_monitoring": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("CMP-003", "EC2_INSTANCE", {"imdsv2_required": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")

    def test_log_001_audit_logging(self):
        _, fail_res = self._eval("LOG-001", "EC2_INSTANCE", {"audit_logging_enabled": False})
        self.assertEqual(fail_res.status, "FAIL")
        self.assertEqual(fail_res.severity, "HIGH")
        self.assertFalse(fail_res.evidence["audit_logging_enabled"])

        _, pass_res = self._eval("LOG-001", "SECURITY_GROUP", {"flow_logs_enabled": True})
        self.assertEqual(pass_res.status, "PASS")

        _, miss_res = self._eval("LOG-001", "EC2_INSTANCE", {"imdsv2_required": True})
        self.assertEqual(miss_res.status, "NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
