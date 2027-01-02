# Synthetic cost and usage attribution

attribution.tf exposes raw attribution_plan input for attribution/allocate.py.
The basis is exactly one projected dimension: cpu_millicores (default), memory_mib
or pods, taken from the existing per-tenant limit-times-replica projection. It is
not sampled utilization, actual bills, authenticated ownership or real pricing.
synthetic_cost_units is an indivisible fictional quantity, integer 0..1000000000,
with default zero. It has no currency or payment meaning.

From the repository root with Python 3.10 or newer:

```sh
python -m attribution.allocate examples/attribution-input.json --scope preview --environment sandbox --tenants alpha beta
```

The checked-in raw fixture matches the native plan for examples/attribution.tfvars.json.
To use a different local plan, extract planned_values.outputs.attribution_plan.value
from `terraform show -json` on its saved plan; do not pass the entire Terraform
wrapper and do not apply infrastructure just to generate input. The helper in
tests/tf_plan.py demonstrates disposable native plan extraction.

## Exact allocation contract

The caller independently supplies scope, environment and the full expected tenant
catalog. Input must match all three and contain exactly the documented version-1
fields. Missing/extra tenants, duplicate expected keys, unknown fields, positive
authority flags, unsupported basis, and invalid aliases/integers fail. Weights and
units are actual nonnegative JSON integers at most one billion; booleans, strings,
floats (including 1.0), nonfinite numbers and duplicate members are rejected by the
CLI. Input is UTF-8 at most 1 MiB; integer tokens are length-bounded.

Each tenant first receives floor(total_units * weight / total_weight). Remaining
units go in descending remainder order, with lexical tenant-key ties. Python
integer arithmetic avoids floating-point rounding. Results are nonnegative and
sum exactly to total_units; zero-weight tenants receive zero. Input/map order does
not change results. Empty or all-zero weights are supported only for zero units;
positive units without positive weight fail instead of inventing an equal split.

For the equal-weight fixture, 101 fictional units become alpha=51 and beta=50.
This tie rule is deterministic, not proof of economic fairness. Terraform keeps
its ordinary conversions; the separate Python wire contract deliberately requires
actual integers. Native Terraform JSON output normalizes integral declared values.

## Outcomes and authority

CLI exit 0 prints scoped per-tenant references, weights and allocated units. Exit
2 prints a generic stderr diagnostic with no JSON report for malformed, unsupported,
unbound or unreadable input. Files are never changed. The callable allocate function
raises validation errors without a positive result; it does no I/O or networking.

Every report keeps execution_enabled, evidence_verified and billing_observed false.
A caller can supply fictional weights and units; matching context does not verify
them against a provider. There is no cost API, database, credential discovery,
account connection, invoice, chargeback, enforcement, reservation or deployment.
