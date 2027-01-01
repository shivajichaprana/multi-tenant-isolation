# Declared resource controls

limits.tf, quotas.tf and throttling.tf add provider-free intent for existing scoped
tenants. They create no workload, quota object, API gateway, scheduler or controller.
All three outputs retain execution_enabled, enforcement_configured,
isolation_verified and performance_verified false. A valid plan is not evidence
of real limits, live capacity, fairness or noisy-neighbour protection.

## Limits and quotas

Every override is a full object keyed by a declared tenant. Missing tenant entries
use the documented default; partial objects are not merged with defaults. Unknown
tenant keys fail the plan. Each map has at most 25 entries. Terraform's normal
numeric/string conversion and extra-object-attribute removal apply, not strict JSON
validation. Top-level null uses the non-null default; nested null overrides fail.

| Limit field | Inclusive range | Default |
| --- | --- | --- |
| cpu_request_millicores | 10..4000 | 250 |
| cpu_limit_millicores | 10..8000 | 500 |
| memory_request_mib | 16..8192 | 256 |
| memory_limit_mib | 16..16384 | 512 |
| replicas | 0..10 | 1 |

Values must be integral and each request must be no greater than its corresponding
limit. CPU and memory values are per replica. Projected CPU/memory use the full
limit multiplied by replicas; projected pods equal replicas. Zero declared replicas
produce zero projected usage, without stopping any real workload.

| Tenant quota field | Inclusive range | Default |
| --- | --- | --- |
| cpu_millicores | 1..80000 | 2000 |
| memory_mib | 16..131072 | 4096 |
| pods | 1..100 | 5 |

Each projected tenant vector must fit its quota, with equality allowed. An additional
namespace-model shared pool bounds the sum of all projected tenant vectors. Its
CPU/memory/pod defaults are 16000/32768/100; each configurable field is a positive
integer at most 4000000. The pool is a declared model, not measured capacity or an
account-model physical shared boundary. Tenant quota ceilings may sum above the
pool: checks use current projected workload limits, not reservations of quota caps.
There is no admission lock, usage observation, autoscaling or concurrent reservation.

## Throttling intent

Per-tenant tenant_throttling objects specify requests_per_second (integer 1..1000,
default 10) and burst_requests (integer 1..2000, default 20). This model requires
burst to be at least the numerical rate, representing at least one second's nominal
allowance. The algorithm_intent label is token_bucket; no bucket algorithm, clock,
queue, request counting, rate limiting or gateway is implemented. Different tenant
entries remain separate; no global rate or fairness verdict is inferred.

## Example

After local init, from the repository root:

```sh
terraform plan -input=false -refresh=false -var-file=examples/limits.tfvars.json
```

Alpha declares two replicas at larger limits, exact per-tenant quotas and an
explicit rate; beta retains defaults. The combined namespace-model projection is
2500 CPU millicores, 2560 MiB and 3 pods. No Kubernetes/cloud connection, performance
load, allocation or deployment is involved. Existing ingress/egress declarations
and direct account/namespace modules remain unchanged.
