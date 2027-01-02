"""Independent standard-library/native Terraform contracts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from attribution.allocate import allocate  # noqa: E402
from tests.tf_plan import plan  # noqa: E402


def main() -> None:
    values = json.loads((ROOT / "examples/scaffold.tfvars.json").read_text())
    report = plan(values)["scaffold"]
    assert report["execution_enabled"] is report["isolation_verified"] is False
    assert report["scope"] == "preview"
    source = json.loads((ROOT / "examples/tenants.tfvars.json").read_text())
    models = plan(source)["isolation_models"]
    for name in ["account_per_tenant", "namespace_per_tenant"]:
        assert models[name]["tenant_count"] == 2
        assert set(models[name]["domains"]) == {"alpha", "beta"}
        assert models[name]["execution_enabled"] is models[name]["isolation_verified"] is False
    plan({"tenant_keys": ["alpha", "alpha"]}, expected=1)
    segmentation = json.loads((ROOT / "examples/segmentation.tfvars.json").read_text())
    result = plan(segmentation)
    assert result["network_plan"]["ingress_matrix"]["alpha"]["beta"] is False
    assert result["network_plan"]["ingress_matrix"]["alpha"]["alpha"] is True
    assert len(result["egress_plan"]["tenants"]["alpha"]["allowed_rules"]) == 2
    assert result["egress_plan"]["tenants"]["beta"]["allowed_rules"] == []
    assert result["egress_plan"]["enforcement_configured"] is False
    plan({"tenant_keys": ["alpha"], "egress_rules": {"unknown": []}}, expected=1)
    controls = json.loads((ROOT / "examples/limits.tfvars.json").read_text())
    result = plan(controls)
    assert result["quotas_plan"]["namespace_model_projected_total"] == {
        "cpu_millicores": 2500,
        "memory_mib": 2560,
        "pods": 3,
    }
    assert result["throttling_plan"]["tenants"]["alpha"]["rate"]["requests_per_second"] == 25
    assert result["throttling_plan"]["tenants"]["beta"]["rate"]["requests_per_second"] == 10
    for name in ["limits_plan", "quotas_plan", "throttling_plan"]:
        assert (
            result[name]["enforcement_configured"] is result[name]["performance_verified"] is False
        )
    plan(
        {
            "tenant_keys": ["alpha"],
            "shared_capacity": {"cpu_millicores": 499, "memory_mib": 512, "pods": 1},
        },
        expected=1,
    )
    attribution = json.loads((ROOT / "examples/attribution.tfvars.json").read_text())
    raw = plan(attribution)["attribution_plan"]
    assert raw == json.loads((ROOT / "examples/attribution-input.json").read_text())
    shares = allocate(raw, scope="preview", environment="sandbox", tenant_keys=["alpha", "beta"])
    assert shares["total_units"] == 101 and shares["billing_observed"] is False
    print("Native declaration examples passed; execution disabled, isolation unverified.")


if __name__ == "__main__":
    main()
