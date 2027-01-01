variable "tenant_limits" {
  description = "Synthetic scoped full-object overrides; no enforcement is configured."
  type = map(object({
    cpu_request_millicores = number
    cpu_limit_millicores   = number
    memory_request_mib     = number
    memory_limit_mib       = number
    replicas               = number
  }))
  default  = {}
  nullable = false
  validation {
    condition     = length(var.tenant_limits) <= 25 && alltrue([for key, v in var.tenant_limits : v == null ? false : (v.cpu_request_millicores == floor(v.cpu_request_millicores) && v.cpu_request_millicores >= 10 && v.cpu_request_millicores <= 4000 && v.cpu_limit_millicores == floor(v.cpu_limit_millicores) && v.cpu_limit_millicores >= 10 && v.cpu_limit_millicores <= 8000 && v.memory_request_mib == floor(v.memory_request_mib) && v.memory_request_mib >= 16 && v.memory_request_mib <= 8192 && v.memory_limit_mib == floor(v.memory_limit_mib) && v.memory_limit_mib >= 16 && v.memory_limit_mib <= 16384 && v.replicas == floor(v.replicas) && v.replicas >= 0 && v.replicas <= 10 && v.cpu_request_millicores <= v.cpu_limit_millicores && v.memory_request_mib <= v.memory_limit_mib)])
    error_message = "Use bounded integral tenant_limits declarations with consistent field relationships."
  }
}
locals {
  default_limits   = { cpu_request_millicores = 250, cpu_limit_millicores = 500, memory_request_mib = 256, memory_limit_mib = 512, replicas = 1 }
  effective_limits = { for key in var.tenant_keys : key => lookup(var.tenant_limits, key, local.default_limits) }
}
output "limits_plan" {
  value = {
    tenants = { for key in var.tenant_keys : key => {
      tenant_reference       = local.tenant_references[key]
      limits                 = local.effective_limits[key]
      execution_enabled      = false
      enforcement_configured = false
      performance_verified   = false
    } }
    execution_enabled      = false
    enforcement_configured = false
    isolation_verified     = false
    performance_verified   = false
  }
  precondition {
    condition     = length(setsubtract(toset(keys(var.tenant_limits)), toset(var.tenant_keys))) == 0
    error_message = "Limit overrides must belong to declared tenants."
  }
}
