variable "egress_rules" {
  description = "Synthetic per-tenant allowlist; omission denies all outbound intent."
  type = map(list(object({
    destination_alias = string
    protocol          = string
    port              = number
  })))
  default  = {}
  nullable = false
  validation {
    condition = length(var.egress_rules) <= 25 && alltrue([
      for key, rules in var.egress_rules : rules == null ? false : (
        length(rules) <= 4 && length(distinct([for rule in rules : jsonencode(rule)])) == length(rules) && alltrue([
          for rule in rules : rule == null ? false : (
            contains(["dns-resolver", "artifact-mirror", "telemetry-sink"], rule.destination_alias) &&
            contains(["tcp", "udp"], rule.protocol) &&
            rule.port == floor(rule.port) && rule.port >= 1 && rule.port <= 65535 &&
            (rule.destination_alias == "dns-resolver" ? rule.port == 53 : rule.protocol == "tcp" && rule.port == 443)
          )
        ])
      )
    ])
    error_message = "Use at most four unique supported alias/protocol/port rules per tenant."
  }
}

locals {
  canonical_egress = { for key in var.tenant_keys : key => {
    for rule in lookup(var.egress_rules, key, []) : "${rule.destination_alias}/${rule.protocol}/${rule.port}" => rule
  } }
}

output "egress_plan" {
  description = "Synthetic outbound intent; no DNS, endpoint lookup or network enforcement."
  value = {
    scope       = var.scope
    environment = var.environment
    tenants = { for key in var.tenant_keys : key => {
      tenant_reference       = local.tenant_references[key]
      default_deny_egress    = true
      allowed_rules          = [for identity in sort(keys(local.canonical_egress[key])) : local.canonical_egress[key][identity]]
      enforcement_configured = false
      reachability_verified  = false
    } }
    execution_enabled      = false
    enforcement_configured = false
    isolation_verified     = false
    reachability_verified  = false
  }
  precondition {
    condition     = length(setsubtract(toset(keys(var.egress_rules)), toset(var.tenant_keys))) == 0
    error_message = "Egress keys must belong to the declared tenant catalog."
  }
}
