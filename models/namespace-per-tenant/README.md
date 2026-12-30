# Namespace-per-tenant declaration

Native Terraform output-only module with scope, environment and tenant_keys inputs.
Defaults and bounds match the [root contract](../../README.md). Output model.domains
contains a distinct namespace_alias (scope-environment-key) and tenant_reference
for each tenant, while cluster_alias (scope-environment-shared) is shared.

The shared cluster is intentional: distinct namespace names do not establish hard
isolation. No Kubernetes API, namespace, RBAC, admission rule, network policy or
quota is configured. isolation_verified and execution_enabled remain false for the
model and every tenant. Direct module calls validate inputs independently; empty
input produces an empty domain map.
