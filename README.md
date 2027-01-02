# Multi-tenant isolation

Provider-free Terraform declarations for comparing tenant isolation models. Both models
validate synthetic nonproduction scopes and expose disabled execution and
unverified-isolation flags. It contains no provider, backend, resource executor,
account creation, Kubernetes connection, credential discovery or deployment.

Use Terraform 1.5 or newer (below 2.0), from the repository root:

```sh
terraform init -backend=false -input=false
terraform validate -no-color
terraform plan -input=false -refresh=false -var-file=examples/tenants.tfvars.json
```

Names are caller declarations, not authenticated environments. Only sandbox,
development and test are accepted. Scope is 1..12 lowercase alphanumeric characters
with single interior hyphens, starting with a letter; prod/production/live are
reserved. Terraform's normal type conversions apply. Explicit null for a variable
with a non-null default selects that default. No output establishes real isolation.

## Development

Use Python 3.10 or newer in a local environment with requirements-dev.txt installed:

```sh
python -m pytest -q --strict-config --strict-markers
python -m ruff check .
python -m ruff format --check .
python -m mypy --strict attribution tests
terraform fmt -check -recursive
python tests/check_examples.py
```

CI tests Python 3.10/3.13 with Terraform 1.5.7, plus a standalone stdlib/Terraform
example job. ci-complete requires both results to succeed. Tests copy declarations
into disposable directories and isolate inherited TF_* overrides; no infrastructure
is applied and no cloud provider package is downloaded.

## Isolation models

The root composes both models for comparison, not allocation or an admission
recommendation. [Account-per-tenant](models/account-per-tenant/README.md) declares
one account alias per tenant; [namespace-per-tenant](models/namespace-per-tenant/README.md)
declares one namespace alias per tenant in a shared cluster alias. Names include
scope and environment; references are scope/environment/key. The same tenant key
in a different scope/environment has a different declared domain.

`tenant_keys` is a list of at most 25 distinct canonical aliases, each 1..20
characters, starting with a lowercase letter and allowing single interior hyphens.
Empty input is valid and declares zero domains. Explicit null selects the non-null
default. Terraform's ordinary string conversions apply; these aliases are not
validated customer identities. Input order does not affect the normalized maps.

Account aliases are not real account IDs, organization membership or IAM boundaries.
Namespace aliases are not Kubernetes namespaces, network policies or security
boundaries. Both models keep isolation_verified and execution_enabled false at
model and tenant levels. No credential, actual account number, cluster endpoint or
provider connection input is defined. There is no infrastructure
resource, backend or external module. Real network/resource enforcement, identity enforcement and
live isolation evidence are not implemented.

A correct local plan proves only that declarations satisfy this model. It does
not establish isolation, regulatory suitability, protection from noisy neighbours,
real allocation, deployment or security enforcement.

## Network and egress declarations

[Network intent](docs/network-intent.md) adds a self-only ingress matrix and bounded
per-tenant synthetic outbound allowlists. Both outputs bind the existing scoped
tenant references. Defaults declare denial, including DNS, without implementing
enforcement. The segmentation example and exact supported tuples are documented
there; no address lookup, provider connection or packet/reachability test occurs.

## Resource and request-rate controls

[Declared resource controls](docs/resource-controls.md) add full per-tenant limit,
quota and throttling objects, with bounded defaults and plan-time consistency
checks. The namespace model checks aggregate projected limits against a declared
shared pool. These are neither deployed constraints nor capacity reservations,
measured performance or noisy-neighbour guarantees. The exact ranges, defaults,
conversion semantics and example are documented in that reference.

## Local attribution

[Cost and usage attribution](docs/attribution.md) allocates fictional indivisible
units over one declared usage dimension with exact integer arithmetic and stable
rounding. Scope, environment and the complete tenant catalog must match independent
caller expectations. No billing data is fetched or verified, and no real charge,
provider action or deployment occurs.
