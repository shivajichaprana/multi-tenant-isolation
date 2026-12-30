# Multi-tenant isolation

Provider-free Terraform declarations for comparing tenant isolation models. This
scaffold validates a synthetic nonproduction scope and exposes disabled execution
and unverified-isolation flags. It contains no provider, backend, resource executor,
account creation, Kubernetes connection, credential discovery or deployment.

Use Terraform 1.5 or newer (below 2.0), from the repository root:

```sh
terraform init -backend=false -input=false
terraform validate -no-color
terraform plan -input=false -refresh=false -var-file=examples/scaffold.tfvars.json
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
python -m mypy --strict tests
terraform fmt -check -recursive
python tests/check_examples.py
```

CI tests Python 3.10/3.13 with Terraform 1.5.7, plus a standalone stdlib/Terraform
example job. ci-complete requires both results to succeed. Tests copy declarations
into disposable directories and isolate inherited TF_* overrides; no infrastructure
is applied and no cloud provider package is downloaded.
