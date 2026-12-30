# Account-per-tenant declaration

Native Terraform output-only module with scope, environment and tenant_keys inputs.
Defaults and bounds match the [root contract](../../README.md). Output model.domains
contains one account_alias and tenant_reference per unique key. The alias is
scope-environment-key; boundary_intent is dedicated_account.

These are fictional aliases, not AWS account numbers, organization operations,
IAM/SCP policies, physical separation or verified security boundaries. No provider
is configured and no account is created. isolation_verified and execution_enabled
remain false for the model and every tenant. Direct module calls validate inputs
independently; empty input produces an empty domain map.
