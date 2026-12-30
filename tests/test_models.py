from pathlib import Path

import pytest

from tests.tf_plan import ROOT, plan

MODELS = ["account_per_tenant", "namespace_per_tenant"]


def test_empty_models_and_flags() -> None:
    output = plan({})["isolation_models"]
    assert output["execution_enabled"] is output["isolation_verified"] is False
    for name in MODELS:
        model = output[name]
        assert model["tenant_count"] == 0 and model["domains"] == {}
        assert model["execution_enabled"] is model["isolation_verified"] is False


@pytest.mark.parametrize("environment", ["sandbox", "development", "test"])
def test_distinct_tenant_domains_and_shared_cluster(environment: str) -> None:
    values: dict[str, object] = {
        "scope": "sample",
        "environment": environment,
        "tenant_keys": ["alpha", "beta"],
    }
    output = plan(values)["isolation_models"]
    account = output["account_per_tenant"]["domains"]
    namespace = output["namespace_per_tenant"]["domains"]
    assert account["alpha"]["account_alias"] != account["beta"]["account_alias"]
    assert namespace["alpha"]["namespace_alias"] != namespace["beta"]["namespace_alias"]
    assert namespace["alpha"]["cluster_alias"] == namespace["beta"]["cluster_alias"]
    assert namespace["alpha"]["cluster_alias"] == f"sample-{environment}-shared"
    for domains in [account, namespace]:
        for key, row in domains.items():
            assert row["tenant_reference"] == f"sample/{environment}/{key}"
            assert row["execution_enabled"] is row["isolation_verified"] is False
    assert output == plan({**values, "tenant_keys": ["beta", "alpha"]})["isolation_models"]


@pytest.mark.parametrize(
    "keys",
    [
        [""],
        ["A"],
        ["a--b"],
        ["a-"],
        ["-a"],
        ["a/b"],
        ["a\n"],
        ["a" * 21],
        ["a", "a"],
        [f"tenant{i}" for i in range(26)],
    ],
)
def test_invalid_tenant_catalog(keys: list[str]) -> None:
    plan({"tenant_keys": keys}, expected=1)


def test_limits_and_null_default() -> None:
    maximum = [f"tenant{i}" for i in range(25)]
    result = plan({"scope": "a" * 12, "tenant_keys": maximum})["isolation_models"]
    assert result["account_per_tenant"]["tenant_count"] == 25
    assert plan({"tenant_keys": None})["isolation_models"]["namespace_per_tenant"]["domains"] == {}
    assert (
        plan({"tenant_keys": ["a" * 20]})["isolation_models"]["account_per_tenant"]["tenant_count"]
        == 1
    )


@pytest.mark.parametrize("module", ["account-per-tenant", "namespace-per-tenant"])
@pytest.mark.parametrize(
    "invalid",
    [
        {"scope": "production"},
        {"environment": "prod"},
        {"tenant_keys": ["a", "a"]},
        {"tenant_keys": ["bad/name"]},
    ],
)
def test_modules_validate_direct_calls(module: str, invalid: dict[str, object]) -> None:
    source = ROOT / "models" / module
    plan(invalid, source=source, expected=1)


@pytest.mark.parametrize("module", ["account-per-tenant", "namespace-per-tenant"])
def test_direct_module_outputs(module: str) -> None:
    model = plan({"tenant_keys": ["demo"]}, source=ROOT / "models" / module)["model"]
    assert model["kind"] == module and model["tenant_count"] == 1
    assert model["isolation_verified"] is model["execution_enabled"] is False


def test_inherited_terraform_settings_are_isolated(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TF_VAR_scope", "production")
    monkeypatch.setenv("TF_CLI_ARGS_plan", "-not-a-real-flag")
    monkeypatch.setenv("TF_DATA_DIR", str(tmp_path / "unexpected-data"))
    monkeypatch.setenv("TF_LOG_PATH", str(tmp_path / "unexpected-log"))
    assert (
        plan({"tenant_keys": ["demo"]})["isolation_models"]["account_per_tenant"]["scope"]
        == "preview"
    )
    assert list(tmp_path.iterdir()) == []
