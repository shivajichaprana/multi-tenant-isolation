variable "tenant_throttling" {
  description = "Synthetic scoped full-object overrides; no enforcement is configured."
  type = map(object({
    requests_per_second = number
    burst_requests      = number
  }))
  default  = {}
  nullable = false
  validation {
    condition     = length(var.tenant_throttling) <= 25 && alltrue([for key, v in var.tenant_throttling : v == null ? false : (v.requests_per_second == floor(v.requests_per_second) && v.requests_per_second >= 1 && v.requests_per_second <= 1000 && v.burst_requests == floor(v.burst_requests) && v.burst_requests >= 1 && v.burst_requests <= 2000 && v.burst_requests >= v.requests_per_second)])
    error_message = "Use bounded integral tenant_throttling declarations with consistent field relationships."
  }
}
locals {
  default_throttling = { requests_per_second = 10, burst_requests = 20 }
}
output "throttling_plan" {
  value = {
    tenants = { for key in var.tenant_keys : key => {
      tenant_reference       = local.tenant_references[key]
      rate                   = lookup(var.tenant_throttling, key, local.default_throttling)
      algorithm_intent       = "token_bucket"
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
    condition     = length(setsubtract(toset(keys(var.tenant_throttling)), toset(var.tenant_keys))) == 0
    error_message = "Throttle overrides must belong to declared tenants."
  }
}
