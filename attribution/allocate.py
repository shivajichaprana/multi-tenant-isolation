"""Exact integer allocation of fictional units from scoped raw Terraform output."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import NoReturn

MAX_BYTES = 1024 * 1024


def alias(value: object, maximum: int) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value) <= maximum
        or not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", value)
    ):
        raise ValueError("Invalid declared alias.")
    return value


def integer(value: object) -> int:
    if type(value) is not int or not 0 <= value <= 10**9:
        raise ValueError("Invalid bounded integer.")
    return value


def allocate(
    source: object, *, scope: str, environment: str, tenant_keys: list[str]
) -> dict[str, object]:
    scope = alias(scope, 12)
    if scope in {"prod", "production", "live"} or environment not in {
        "sandbox",
        "development",
        "test",
    }:
        raise ValueError("Invalid declared context.")
    if not isinstance(tenant_keys, list) or len(tenant_keys) > 25:
        raise ValueError("Invalid tenant catalog.")
    tenants = [alias(key, 20) for key in tenant_keys]
    if len(set(tenants)) != len(tenants):
        raise ValueError("Duplicate expected tenant.")
    if not isinstance(source, dict) or set(source) != {
        "version",
        "scope",
        "environment",
        "basis",
        "total_units",
        "tenant_weights",
        "execution_enabled",
        "evidence_verified",
    }:
        raise ValueError("Invalid raw attribution input.")
    if (
        type(source["version"]) is not int
        or source["version"] != 1
        or source["scope"] != scope
        or source["environment"] != environment
        or source["basis"] not in ["cpu_millicores", "memory_mib", "pods"]
        or source["execution_enabled"] is not False
        or source["evidence_verified"] is not False
    ):
        raise ValueError("Attribution context or authority mismatch.")
    weights = source["tenant_weights"]
    if not isinstance(weights, dict) or set(weights) != set(tenants):
        raise ValueError("Tenant coverage mismatch.")
    normalized = {key: integer(weights[key]) for key in sorted(tenants)}
    total = integer(source["total_units"])
    denominator = sum(normalized.values())
    if denominator == 0 and total != 0:
        raise ValueError("Positive units require positive usage.")
    shares = {
        key: total * weight // denominator if denominator else 0
        for key, weight in normalized.items()
    }
    remainders = {
        key: total * weight % denominator if denominator else 0
        for key, weight in normalized.items()
    }
    ordered = sorted(tenants, key=lambda key: (-remainders[key], key))
    for key in ordered[: total - sum(shares.values())]:
        shares[key] += 1
    assert sum(shares.values()) == total
    return {
        "scope": scope,
        "environment": environment,
        "basis": source["basis"],
        "total_units": total,
        "weight_total": denominator,
        "tenants": {
            key: {
                "tenant_reference": f"{scope}/{environment}/{key}",
                "weight": normalized[key],
                "allocated_units": shares[key],
            }
            for key in sorted(tenants)
        },
        "execution_enabled": False,
        "evidence_verified": False,
        "billing_observed": False,
    }


def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON member.")
        result[key] = value
    return result


def reject(value: str) -> NoReturn:
    raise ValueError("Unsupported JSON numeric form.")


def read_input(path: Path) -> object:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Input exceeds byte limit.")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=pairs,
        parse_float=reject,
        parse_constant=reject,
        parse_int=lambda value: int(value) if len(value) <= 16 else reject(value),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--tenants", nargs="*", required=True)
    args = parser.parse_args()
    try:
        result = allocate(
            read_input(args.input),
            scope=args.scope,
            environment=args.environment,
            tenant_keys=args.tenants,
        )
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        print("Cannot allocate supported local attribution input.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
