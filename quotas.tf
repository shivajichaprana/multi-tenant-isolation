variable "tenant_quotas" {
  description = "Synthetic scoped full-object overrides; no enforcement is configured."
  type = map(object({
    cpu_millicores = number
    memory_mib     = number
    pods           = number
  }))
  default  = {}
  nullable = false
  validation {
    condition     = length(var.tenant_quotas) <= 25 && alltrue([for key, v in var.tenant_quotas : v == null ? false : (v.cpu_millicores == floor(v.cpu_millicores) && v.cpu_millicores >= 1 && v.cpu_millicores <= 80000 && v.memory_mib == floor(v.memory_mib) && v.memory_mib >= 16 && v.memory_mib <= 131072 && v.pods == floor(v.pods) && v.pods >= 1 && v.pods <= 100)])
    error_message = "Use bounded integral tenant_quotas declarations with consistent field relationships."
  }
}
variable "shared_capacity" {
  description = "Declared namespace-model pool, not measured or reserved capacity."
  type        = object({ cpu_millicores = number, memory_mib = number, pods = number })
  default     = { cpu_millicores = 16000, memory_mib = 32768, pods = 100 }
  nullable    = false
  validation {
    condition     = alltrue([for value in [var.shared_capacity.cpu_millicores, var.shared_capacity.memory_mib, var.shared_capacity.pods] : value == floor(value) && value >= 1 && value <= 4000000])
    error_message = "Shared capacity fields must be positive bounded integers."
  }
}
locals {
  default_quotas   = { cpu_millicores = 2000, memory_mib = 4096, pods = 5 }
  effective_quotas = { for key in var.tenant_keys : key => lookup(var.tenant_quotas, key, local.default_quotas) }
  projected_usage = { for key, v in local.effective_limits : key => {
    cpu_millicores = v.cpu_limit_millicores * v.replicas
    memory_mib     = v.memory_limit_mib * v.replicas
    pods           = v.replicas
  } }
  projected_total = {
    cpu_millicores = sum(concat([0], [for v in values(local.projected_usage) : v.cpu_millicores]))
    memory_mib     = sum(concat([0], [for v in values(local.projected_usage) : v.memory_mib]))
    pods           = sum(concat([0], [for v in values(local.projected_usage) : v.pods]))
  }
}
output "quotas_plan" {
  value = {
    tenants = { for key in var.tenant_keys : key => {
      tenant_reference = local.tenant_references[key]
      quota            = local.effective_quotas[key]
      projected        = local.projected_usage[key]
    } }
    namespace_model_shared_capacity = var.shared_capacity
    namespace_model_projected_total = local.projected_total
    execution_enabled               = false
    enforcement_configured          = false
    isolation_verified              = false
    performance_verified            = false
  }
  precondition {
    condition     = length(setsubtract(toset(keys(var.tenant_quotas)), toset(var.tenant_keys))) == 0
    error_message = "Quota overrides must belong to declared tenants."
  }
  precondition {
    condition     = alltrue([for key, v in local.projected_usage : v.cpu_millicores <= local.effective_quotas[key].cpu_millicores && v.memory_mib <= local.effective_quotas[key].memory_mib && v.pods <= local.effective_quotas[key].pods])
    error_message = "Projected tenant limits exceed a declared quota."
  }
  precondition {
    condition     = local.projected_total.cpu_millicores <= var.shared_capacity.cpu_millicores && local.projected_total.memory_mib <= var.shared_capacity.memory_mib && local.projected_total.pods <= var.shared_capacity.pods
    error_message = "Projected namespace-model usage exceeds the declared shared pool."
  }
}
