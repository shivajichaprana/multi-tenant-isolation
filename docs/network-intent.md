# Network segmentation and egress intent

The provider-free `network_plan` and `egress_plan` outputs describe policy intent
for the root's scoped tenant catalog. They create no VPC, account, namespace,
security group, network policy, firewall rule or connection. Execution, configured
enforcement, verified isolation and verified reachability all remain false.

## Ingress segmentation

Each segment binds the existing account/cluster/namespace aliases to its exact
scope/environment/tenant reference. Default-deny ingress and cross-tenant denial
are declared intent. The ingress matrix allows only the same tenant key to itself;
it is not a packet evaluator or proof that an account or namespace is isolated.
There is no caller-configurable cross-tenant ingress exception in this model.

The namespace model still shares the declared cluster alias. Naming domains and
intent tables do not enforce security boundaries, distinguish actual workloads,
install selectors, authenticate labels or establish network reachability.

## Outbound allowlists

`egress_rules` maps declared tenant keys to explicit lists. Omission or an empty
list means default-deny outbound intent, including DNS; nothing is implicitly
allowed. Unknown tenant keys fail the plan, even if their lists are empty. Rules
for one tenant never populate another tenant's list.

| Synthetic destination alias | Supported protocol/port tuples |
| --- | --- |
| dns-resolver | tcp/53, udp/53 |
| artifact-mirror | tcp/443 |
| telemetry-sink | tcp/443 |

At most four unique tuples per tenant and 25 map entries are supported. Rule
order is normalized by alias/protocol/port; duplicate tuples, nested null values,
unsupported aliases/protocols/ports and fractional ports fail planning. No wildcard,
allow-all, arbitrary IP/CIDR, hostname or endpoint input is defined. Aliases are
not resolved and do not identify authenticated or trusted actual destinations.

Terraform's ordinary type conversions apply: compatible string/number conversions
can occur, and extra object attributes are discarded by Terraform. Only the three
declared fields (destination_alias, protocol, port) define the intent. This is not
a strict JSON decoder or an implementation of native cloud/Kubernetes policy.
Top-level explicit null uses the non-null empty-map default; nested null lists or
rules are invalid. Unsupported input cannot create a permissive fallback.

## Example and validation limits

From the repository root after `terraform init -backend=false -input=false`:

```sh
terraform plan -input=false -refresh=false -var-file=examples/segmentation.tfvars.json
```

The example declares alpha's artifact-mirror and DNS tuples while beta retains an
empty outbound list. Tests inspect native Terraform JSON plans, canonical ordering,
empty/default inputs, direct scope bindings, invalid tuples and unknown tenant keys.
Plans contain no provider configuration or resource changes. The tests do not
contact a real destination, run network probes, prove enforcement, or deploy policy.
