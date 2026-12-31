from __future__ import annotations

import copy

import pytest

from tests.tf_plan import plan


def rule(
    alias: str = "artifact-mirror", protocol: str = "tcp", port: object = 443
) -> dict[str, object]:
    return {"destination_alias": alias, "protocol": protocol, "port": port}


def test_default_deny_and_tenant_binding() -> None:
    result = plan({"tenant_keys": ["alpha", "beta"]})
    network, egress = result["network_plan"], result["egress_plan"]
    assert network["ingress_matrix"] == {
        "alpha": {"alpha": True, "beta": False},
        "beta": {"alpha": False, "beta": True},
    }
    for key in ["alpha", "beta"]:
        segment = network["segments"][key]
        assert segment["ingress_peer_references"] == [f"preview/sandbox/{key}"]
        assert segment["namespace_alias"] == f"preview-sandbox-{key}"
        assert segment["account_alias"] == f"preview-sandbox-{key}"
        assert segment["default_deny_ingress"] is segment["deny_cross_tenant_ingress"] is True
        assert egress["tenants"][key]["allowed_rules"] == []
        assert egress["tenants"][key]["default_deny_egress"] is True
        for item in [segment, egress["tenants"][key]]:
            assert item["enforcement_configured"] is item["reachability_verified"] is False
    for output in [network, egress]:
        assert output["execution_enabled"] is output["isolation_verified"] is False


@pytest.mark.parametrize(
    "alias,protocol,port",
    [
        ("dns-resolver", "udp", 53),
        ("dns-resolver", "tcp", 53),
        ("artifact-mirror", "tcp", 443),
        ("telemetry-sink", "tcp", 443),
    ],
)
def test_supported_rules_stay_tenant_scoped(alias: str, protocol: str, port: int) -> None:
    selected = rule(alias, protocol, port)
    result = plan({"tenant_keys": ["alpha", "beta"], "egress_rules": {"alpha": [selected]}})
    assert result["egress_plan"]["tenants"]["alpha"]["allowed_rules"] == [selected]
    assert result["egress_plan"]["tenants"]["beta"]["allowed_rules"] == []


@pytest.mark.parametrize(
    "alias,protocol,port",
    [
        ("*", "tcp", 443),
        ("unknown", "tcp", 443),
        ("artifact-mirror", "udp", 443),
        ("dns-resolver", "tcp", 443),
        ("artifact-mirror", "tcp", 0),
        ("artifact-mirror", "tcp", 65536),
        ("artifact-mirror", "tcp", 443.5),
        ("artifact-mirror", "all", 443),
        ("artifact-mirror", "TCP", 443),
        ("artifact-mirror", "tcp", None),
    ],
)
def test_unsupported_rules_rejected(alias: str, protocol: str, port: object) -> None:
    plan(
        {"tenant_keys": ["alpha"], "egress_rules": {"alpha": [rule(alias, protocol, port)]}},
        expected=1,
    )


def test_unknown_tenant_empty_rules_and_duplicates() -> None:
    for tenants in [[], ["alpha"]]:
        plan({"tenant_keys": tenants, "egress_rules": {"unknown": []}}, expected=1)
    plan({"tenant_keys": ["alpha"], "egress_rules": {"alpha": [rule(), rule()]}}, expected=1)
    plan({"tenant_keys": ["alpha"], "egress_rules": {"alpha": [rule()] * 5}}, expected=1)
    plan({"tenant_keys": ["alpha"], "egress_rules": {"alpha": None}}, expected=1)
    plan({"tenant_keys": ["alpha"], "egress_rules": {"alpha": [None]}}, expected=1)


def test_order_independence_maximum_allowlist_and_empty_scope() -> None:
    rules = [
        rule(),
        rule("telemetry-sink"),
        rule("dns-resolver", "udp", 53),
        rule("dns-resolver", "tcp", 53),
    ]
    values: dict[str, object] = {"tenant_keys": ["alpha", "beta"], "egress_rules": {"alpha": rules}}
    before = copy.deepcopy(values)
    result = plan(values)
    other = plan(
        {"tenant_keys": ["beta", "alpha"], "egress_rules": {"alpha": list(reversed(rules))}}
    )
    assert result["network_plan"] == other["network_plan"]
    assert result["egress_plan"] == other["egress_plan"]
    assert values == before
    assert plan({})["network_plan"]["segments"] == {}
    assert plan({})["egress_plan"]["tenants"] == {}


@pytest.mark.parametrize("environment", ["sandbox", "development", "test"])
def test_nonproduction_reference_binding(environment: str) -> None:
    output = plan({"scope": "sample", "environment": environment, "tenant_keys": ["tenant"]})
    assert (
        output["network_plan"]["segments"]["tenant"]["tenant_reference"]
        == f"sample/{environment}/tenant"
    )
    assert (
        output["egress_plan"]["tenants"]["tenant"]["tenant_reference"]
        == f"sample/{environment}/tenant"
    )
