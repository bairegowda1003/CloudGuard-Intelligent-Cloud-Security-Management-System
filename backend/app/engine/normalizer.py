import ipaddress
import json
from typing import Any

from app.engine.types import NormalizedResource, SUPPORTED_RESOURCE_TYPES


def _as_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    return None


def _as_nonneg_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) and value >= 0:
        return float(value)
    return None


def _as_str_list(value: Any) -> list[str] | None:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return [x.strip() for x in value if x.strip()]
    return None


def is_public_internet_cidr(cidr: Any) -> bool:
    """
    Return True only for public/unrestricted internet CIDRs (e.g. 0.0.0.0/0, ::/0,
    or globally routable non-private prefixes). Private RFC-1918, loopback, link-local,
    and RFC-4193 IPv6 ULA ranges return False.
    """
    if not isinstance(cidr, str):
        return False
    raw = cidr.strip()
    if not raw:
        return False
    if raw in ("0.0.0.0/0", "::/0"):
        return True
    try:
        net = ipaddress.ip_network(raw, strict=False)
    except ValueError:
        return False
    if net.prefixlen == 0:
        return True
    if net.is_private or net.is_loopback or net.is_link_local or net.is_reserved or net.is_multicast:
        return False
    return bool(net.is_global)


def parse_port_range(rule: dict[str, Any]) -> tuple[int, int] | None:
    """Extract (from_port, to_port) from simulated rule shapes safely."""
    if "from_port" in rule and "to_port" in rule:
        fp, tp = rule.get("from_port"), rule.get("to_port")
        if (
            isinstance(fp, int)
            and isinstance(tp, int)
            and not isinstance(fp, bool)
            and not isinstance(tp, bool)
            and 0 <= fp <= tp <= 65535
        ):
            return fp, tp
        return None

    port_val = rule.get("port", rule.get("port_range"))
    if isinstance(port_val, int) and not isinstance(port_val, bool):
        return (port_val, port_val) if 0 <= port_val <= 65535 else None

    if isinstance(port_val, str):
        cleaned = port_val.strip().lower()
        if cleaned in ("all", "*"):
            return (0, 65535)
        if "-" in cleaned:
            parts = cleaned.split("-", 1)
            if parts[0].isdigit() and parts[1].isdigit():
                fp, tp = int(parts[0]), int(parts[1])
                if 0 <= fp <= tp <= 65535:
                    return (fp, tp)
        elif cleaned.isdigit():
            p = int(cleaned)
            if 0 <= p <= 65535:
                return (p, p)

    return None


def _normalize_audit_logging(raw: dict[str, Any]) -> bool | None:
    for key in (
        "audit_logging_enabled",
        "flow_logs_enabled",
        "cloudtrail_enabled",
        "audit_logs_enabled",
    ):
        if key in raw:
            return _as_bool(raw[key])
    return None


def _normalize_s3(raw: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    public_access_blocked: bool | None = None
    if "public_access_blocked" in raw:
        public_access_blocked = _as_bool(raw["public_access_blocked"])
        if public_access_blocked is None:
            errors.append("public_access_blocked must be boolean.")
    elif "public_access_block" in raw:
        public_access_blocked = _as_bool(raw["public_access_block"])
        if public_access_blocked is None:
            errors.append("public_access_block must be boolean.")

    acl = raw.get("acl")
    if acl is not None and not isinstance(acl, str):
        errors.append("acl must be string.")
        acl = None

    bucket_policy = raw.get("bucket_policy")
    public_policy = False
    if isinstance(bucket_policy, dict):
        statements = bucket_policy.get("Statement", [bucket_policy])
        if isinstance(statements, dict):
            statements = [statements]
        if isinstance(statements, list):
            for stmt in statements:
                if (
                    isinstance(stmt, dict)
                    and str(stmt.get("Effect", "")).lower() == "allow"
                    and (stmt.get("Principal") == "*" or stmt.get("Principal") == {"AWS": "*"})
                ):
                    public_policy = True

    encryption_enabled: bool | None = None
    if "encryption_enabled" in raw:
        encryption_enabled = _as_bool(raw["encryption_enabled"])
        if encryption_enabled is None:
            errors.append("encryption_enabled must be boolean.")
    elif "encryption" in raw:
        enc_val = raw.get("encryption")
        if isinstance(enc_val, str):
            upper = enc_val.strip().upper()
            if upper in ("NONE", "DISABLED", "FALSE", ""):
                encryption_enabled = False
            else:
                encryption_enabled = True
        elif isinstance(enc_val, bool):
            encryption_enabled = enc_val
        else:
            errors.append("encryption value is malformed.")

    versioning_enabled: bool | None = None
    if "versioning_enabled" in raw:
        versioning_enabled = _as_bool(raw["versioning_enabled"])
        if versioning_enabled is None:
            errors.append("versioning_enabled must be boolean.")
    elif "versioning" in raw:
        ver_val = raw.get("versioning")
        if isinstance(ver_val, str):
            upper = ver_val.strip().upper()
            if upper == "ENABLED":
                versioning_enabled = True
            elif upper in ("SUSPENDED", "DISABLED", "NONE"):
                versioning_enabled = False
        elif isinstance(ver_val, bool):
            versioning_enabled = ver_val
        else:
            errors.append("versioning value is malformed.")

    access_logging_enabled: bool | None = None
    for key in ("access_logging_enabled", "server_access_logging", "logging_enabled"):
        if key in raw:
            access_logging_enabled = _as_bool(raw[key])
            if access_logging_enabled is None:
                errors.append(f"{key} must be boolean.")
            break

    return {
        "public_access_blocked": public_access_blocked,
        "acl": acl.strip().lower() if isinstance(acl, str) else None,
        "public_bucket_policy": public_policy,
        "encryption_enabled": encryption_enabled,
        "versioning_enabled": versioning_enabled,
        "access_logging_enabled": access_logging_enabled,
        "audit_logging_enabled": _normalize_audit_logging(raw),
    }


def _normalize_iam_user(raw: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    mfa_enabled = _as_bool(raw.get("mfa_enabled")) if "mfa_enabled" in raw else None
    if "mfa_enabled" in raw and mfa_enabled is None:
        errors.append("mfa_enabled must be boolean.")

    key_age = (
        _as_nonneg_number(raw.get("access_key_age_days"))
        if "access_key_age_days" in raw
        else None
    )
    if "access_key_age_days" in raw and key_age is None:
        errors.append("access_key_age_days must be non-negative number.")

    perms: list[str] | None = None
    has_perm_key = "permissions" in raw or "attached_policies" in raw
    if has_perm_key:
        combined: list[str] = []
        valid_lists = True
        for key in ("permissions", "attached_policies"):
            if key in raw:
                parsed = _as_str_list(raw[key])
                if parsed is None:
                    errors.append(f"{key} must be a list of strings.")
                    valid_lists = False
                else:
                    combined.extend(parsed)
        if valid_lists:
            perms = combined

    active = _as_bool(raw.get("active")) if "active" in raw else None
    return {
        "mfa_enabled": mfa_enabled,
        "access_key_age_days": key_age,
        "permissions": perms,
        "active": active,
        "audit_logging_enabled": _normalize_audit_logging(raw),
    }


def _normalize_iam_policy(raw: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    statements: list[dict[str, Any]] = []
    if "policy_document" in raw:
        doc = raw.get("policy_document")
        if not isinstance(doc, dict):
            errors.append("policy_document must be an object.")
        else:
            raw_stmts = doc.get("Statement", [])
            if isinstance(raw_stmts, dict):
                raw_stmts = [raw_stmts]
            if isinstance(raw_stmts, list):
                for st in raw_stmts:
                    if isinstance(st, dict):
                        actions = _as_str_list(st.get("Action", [])) or []
                        resources = _as_str_list(st.get("Resource", [])) or []
                        statements.append(
                            {
                                "effect": str(st.get("Effect", "")).strip(),
                                "actions": actions,
                                "resources": resources,
                            }
                        )
            else:
                errors.append("policy_document.Statement must be a list or object.")

    if "statement_effect" in raw or "actions" in raw or "resources" in raw:
        actions = _as_str_list(raw.get("actions", []))
        resources = _as_str_list(raw.get("resources", []))
        if actions is None or resources is None:
            errors.append("actions and resources must be string lists.")
        else:
            statements.append(
                {
                    "effect": str(raw.get("statement_effect", "Allow")).strip(),
                    "actions": actions,
                    "resources": resources,
                }
            )

    wildcard_flag = _as_bool(raw.get("wildcard_permissions")) if "wildcard_permissions" in raw else None
    admin_flag = _as_bool(raw.get("administrative_access")) if "administrative_access" in raw else None

    return {
        "statements": statements if statements else None,
        "wildcard_permissions": wildcard_flag,
        "administrative_access": admin_flag,
        "audit_logging_enabled": _normalize_audit_logging(raw),
    }


def _normalize_ec2(raw: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    imdsv2_required = _as_bool(raw.get("imdsv2_required")) if "imdsv2_required" in raw else None
    if "imdsv2_required" in raw and imdsv2_required is None:
        errors.append("imdsv2_required must be boolean.")

    ebs_encryption_enabled: bool | None = None
    for key in ("ebs_encryption_enabled", "ebs_encrypted"):
        if key in raw:
            ebs_encryption_enabled = _as_bool(raw[key])
            if ebs_encryption_enabled is None:
                errors.append(f"{key} must be boolean.")
            break

    detailed_monitoring_enabled: bool | None = None
    for key in ("detailed_monitoring_enabled", "detailed_monitoring"):
        if key in raw:
            detailed_monitoring_enabled = _as_bool(raw[key])
            if detailed_monitoring_enabled is None:
                errors.append(f"{key} must be boolean.")
            break

    return {
        "imdsv2_required": imdsv2_required,
        "ebs_encryption_enabled": ebs_encryption_enabled,
        "detailed_monitoring_enabled": detailed_monitoring_enabled,
        "attached_security_groups": _as_str_list(raw.get("attached_security_groups")),
        "audit_logging_enabled": _normalize_audit_logging(raw),
    }


def _normalize_security_group(raw: dict[str, Any], errors: list[str]) -> dict[str, Any]:
    raw_rules = None
    for key in ("inbound_rules", "ingress_rules"):
        if key in raw:
            raw_rules = raw[key]
            break

    if raw_rules is None:
        return {
            "inbound_rules": None,
            "audit_logging_enabled": _normalize_audit_logging(raw),
        }

    if not isinstance(raw_rules, list):
        errors.append("inbound_rules must be a list.")
        return {
            "inbound_rules": None,
            "audit_logging_enabled": _normalize_audit_logging(raw),
        }

    parsed_rules: list[dict[str, Any]] = []
    for idx, rule in enumerate(raw_rules):
        if not isinstance(rule, dict):
            errors.append(f"inbound_rules[{idx}] must be an object.")
            return {
                "inbound_rules": None,
                "audit_logging_enabled": _normalize_audit_logging(raw),
            }
        port_range = parse_port_range(rule)
        cidr = rule.get("cidr", rule.get("source_cidr", rule.get("cidr_ipv6")))
        protocol = str(rule.get("protocol", "tcp")).strip().lower()
        if port_range is None or not isinstance(cidr, str) or not cidr.strip():
            errors.append(f"inbound_rules[{idx}] has missing or malformed port/cidr.")
            return {
                "inbound_rules": None,
                "audit_logging_enabled": _normalize_audit_logging(raw),
            }
        parsed_rules.append(
            {
                "protocol": protocol,
                "from_port": port_range[0],
                "to_port": port_range[1],
                "cidr": cidr.strip(),
                "is_public": is_public_internet_cidr(cidr),
            }
        )

    return {
        "inbound_rules": parsed_rules,
        "audit_logging_enabled": _normalize_audit_logging(raw),
    }


def normalize_resource_configuration(
    *,
    resource_id: int,
    resource_name: str,
    resource_type: str,
    resource_identifier: str,
    region: str,
    environment: str,
    configuration_json: str | None,
) -> NormalizedResource:
    """Parse, validate, and normalize a simulated cloud resource configuration safely."""
    errors: list[str] = []
    if resource_type not in SUPPORTED_RESOURCE_TYPES:
        errors.append(f"Unsupported resource_type '{resource_type}'.")
        return NormalizedResource(
            resource_id=resource_id,
            resource_name=resource_name,
            resource_type=resource_type,
            resource_identifier=resource_identifier,
            region=region,
            environment=environment,
            is_valid=False,
            validation_errors=errors,
        )

    if not configuration_json or not configuration_json.strip():
        errors.append("Empty configuration_json.")
        return NormalizedResource(
            resource_id=resource_id,
            resource_name=resource_name,
            resource_type=resource_type,
            resource_identifier=resource_identifier,
            region=region,
            environment=environment,
            is_valid=False,
            validation_errors=errors,
        )

    try:
        raw = json.loads(configuration_json)
    except json.JSONDecodeError as exc:
        errors.append(f"Malformed JSON configuration: {exc.msg}")
        return NormalizedResource(
            resource_id=resource_id,
            resource_name=resource_name,
            resource_type=resource_type,
            resource_identifier=resource_identifier,
            region=region,
            environment=environment,
            is_valid=False,
            validation_errors=errors,
        )

    if not isinstance(raw, dict) or not raw:
        errors.append("Configuration JSON must be a non-empty object.")
        return NormalizedResource(
            resource_id=resource_id,
            resource_name=resource_name,
            resource_type=resource_type,
            resource_identifier=resource_identifier,
            region=region,
            environment=environment,
            is_valid=False,
            validation_errors=errors,
        )

    if resource_type == "S3_BUCKET":
        normalized = _normalize_s3(raw, errors)
    elif resource_type == "IAM_USER":
        normalized = _normalize_iam_user(raw, errors)
    elif resource_type == "IAM_POLICY":
        normalized = _normalize_iam_policy(raw, errors)
    elif resource_type == "EC2_INSTANCE":
        normalized = _normalize_ec2(raw, errors)
    else:
        normalized = _normalize_security_group(raw, errors)

    return NormalizedResource(
        resource_id=resource_id,
        resource_name=resource_name,
        resource_type=resource_type,
        resource_identifier=resource_identifier,
        region=region,
        environment=environment,
        is_valid=len(errors) == 0,
        validation_errors=errors,
        raw_config=raw,
        normalized=normalized,
    )
