variable "synthetic_cost_units" {
  description = "Fictional indivisible units for local attribution; not currency or billing."
  type        = number
  default     = 0
  nullable    = false
  validation {
    condition     = var.synthetic_cost_units == floor(var.synthetic_cost_units) && var.synthetic_cost_units >= 0 && var.synthetic_cost_units <= 1000000000
    error_message = "Use integral fictional units from zero through one billion."
  }
}
variable "allocation_basis" {
  description = "One declared projected usage dimension, never mixed-unit arithmetic."
  type        = string
  default     = "cpu_millicores"
  nullable    = false
  validation {
    condition     = contains(["cpu_millicores", "memory_mib", "pods"], var.allocation_basis)
    error_message = "Select cpu_millicores, memory_mib or pods."
  }
}
locals {
  attribution_weights = { for key in var.tenant_keys : key => local.projected_usage[key][var.allocation_basis] }
}
output "attribution_plan" {
  description = "Raw local allocator input, not measured cost or verified ownership."
  value = {
    version           = 1
    scope             = var.scope
    environment       = var.environment
    basis             = var.allocation_basis
    total_units       = var.synthetic_cost_units
    tenant_weights    = local.attribution_weights
    execution_enabled = false
    evidence_verified = false
  }
  precondition {
    condition     = var.synthetic_cost_units == 0 || sum(concat([0], values(local.attribution_weights))) > 0
    error_message = "Positive fictional units require positive declared usage."
  }
}
