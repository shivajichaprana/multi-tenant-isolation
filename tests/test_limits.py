from __future__ import annotations

import copy

import pytest

from tests.tf_plan import plan

LIMITS = {
    "cpu_request_millicores": 250,
    "cpu_limit_millicores": 500,
    "memory_request_mib": 256,
    "memory_limit_mib": 512,
    "replicas": 1,
}
QUOTA = {"cpu_millicores": 2000, "memory_mib": 4096, "pods": 5}
RATE = {"requests_per_second": 10, "burst_requests": 20}


def test_defaults_scope_binding_and_disabled_flags() -> None:
    result = plan({"tenant_keys": ["alpha", "beta"]})
    for name in ["limits_plan", "quotas_plan", "throttling_plan"]:
        report = result[name]
        for flag in [
            "execution_enabled",
            "enforcement_configured",
            "isolation_verified",
            "performance_verified",
        ]:
            assert report[flag] is False
        for key in ["alpha", "beta"]:
            assert report["tenants"][key]["tenant_reference"] == f"preview/sandbox/{key}"
    assert result["limits_plan"]["tenants"]["alpha"]["limits"] == LIMITS
    assert result["quotas_plan"]["namespace_model_projected_total"] == {
        "cpu_millicores": 1000,
        "memory_mib": 1024,
        "pods": 2,
    }
    assert result["throttling_plan"]["tenants"]["alpha"]["rate"] == RATE


@pytest.mark.parametrize(
    "field,value",
    [
        ("cpu_request_millicores", 0),
        ("cpu_limit_millicores", 8001),
        ("memory_request_mib", 8),
        ("memory_limit_mib", 16385),
        ("replicas", -1),
        ("replicas", 11),
        ("replicas", 1.5),
        ("cpu_request_millicores", 501),
        ("memory_request_mib", 513),
    ],
)
def test_invalid_limits(field: str, value: int | float) -> None:
    plan(
        {"tenant_keys": ["alpha"], "tenant_limits": {"alpha": {**LIMITS, field: value}}}, expected=1
    )


@pytest.mark.parametrize("field", ["cpu_millicores", "memory_mib", "pods"])
def test_quota_and_shared_capacity_boundaries(field: str) -> None:
    needed = {"cpu_millicores": 500, "memory_mib": 512, "pods": 1}
    values: dict[str, object] = {
        "tenant_keys": ["alpha"],
        "tenant_quotas": {"alpha": needed},
        "shared_capacity": needed,
    }
    assert plan(values)["quotas_plan"]["tenants"]["alpha"]["projected"] == needed
    plan({**values, "tenant_quotas": {"alpha": {**needed, field: needed[field] - 1}}}, expected=1)
    plan({**values, "shared_capacity": {**needed, field: needed[field] - 1}}, expected=1)


def test_replica_products_and_aggregate_pool() -> None:
    limits = {**LIMITS, "replicas": 4}
    result = plan({"tenant_keys": ["alpha"], "tenant_limits": {"alpha": limits}})
    assert result["quotas_plan"]["tenants"]["alpha"]["projected"] == {
        "cpu_millicores": 2000,
        "memory_mib": 2048,
        "pods": 4,
    }
    plan(
        {
            "tenant_keys": ["alpha", "beta"],
            "tenant_limits": {"alpha": limits, "beta": limits},
            "shared_capacity": {"cpu_millicores": 3999, "memory_mib": 8192, "pods": 10},
        },
        expected=1,
    )
    zero = plan({"tenant_keys": ["alpha"], "tenant_limits": {"alpha": {**LIMITS, "replicas": 0}}})
    assert zero["quotas_plan"]["namespace_model_projected_total"] == {
        "cpu_millicores": 0,
        "memory_mib": 0,
        "pods": 0,
    }


@pytest.mark.parametrize(
    "rate",
    [
        {"requests_per_second": 0, "burst_requests": 1},
        {"requests_per_second": 1001, "burst_requests": 2000},
        {"requests_per_second": 10, "burst_requests": 9},
        {"requests_per_second": 10.5, "burst_requests": 20},
        {"requests_per_second": 1, "burst_requests": 2001},
    ],
)
def test_invalid_throttling(rate: dict[str, int | float]) -> None:
    plan({"tenant_keys": ["alpha"], "tenant_throttling": {"alpha": rate}}, expected=1)


@pytest.mark.parametrize(
    "name,override",
    [("tenant_limits", LIMITS), ("tenant_quotas", QUOTA), ("tenant_throttling", RATE)],
)
def test_override_binding_and_nested_null(name: str, override: dict[str, int]) -> None:
    plan({"tenant_keys": ["alpha"], name: {"unknown": override}}, expected=1)
    plan({"tenant_keys": [], name: {"unknown": override}}, expected=1)
    plan({"tenant_keys": ["alpha"], name: {"alpha": None}}, expected=1)


def test_tenant_separation_order_empty_and_input_preservation() -> None:
    values: dict[str, object] = {
        "tenant_keys": ["alpha", "beta"],
        "tenant_throttling": {"alpha": {"requests_per_second": 1000, "burst_requests": 2000}},
    }
    before = copy.deepcopy(values)
    result = plan(values)
    assert result["throttling_plan"]["tenants"]["alpha"]["rate"]["requests_per_second"] == 1000
    assert result["throttling_plan"]["tenants"]["beta"]["rate"] == RATE
    other = plan({**values, "tenant_keys": ["beta", "alpha"]})
    for name in ["limits_plan", "quotas_plan", "throttling_plan"]:
        assert result[name] == other[name]
    assert before == values
    empty = plan({})
    assert empty["quotas_plan"]["namespace_model_projected_total"] == {
        "cpu_millicores": 0,
        "memory_mib": 0,
        "pods": 0,
    }
    assert empty["throttling_plan"]["tenants"] == {}
