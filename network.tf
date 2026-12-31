locals {
  tenant_references = { for key in var.tenant_keys : key => "${var.scope}/${var.environment}/${key}" }
  tenant_segments = { for key in var.tenant_keys : key => {
    tenant_reference          = local.tenant_references[key]
    account_alias             = module.account_per_tenant.model.domains[key].account_alias
    cluster_alias             = module.namespace_per_tenant.model.domains[key].cluster_alias
    namespace_alias           = module.namespace_per_tenant.model.domains[key].namespace_alias
    ingress_peer_references   = [local.tenant_references[key]]
    default_deny_ingress      = true
    deny_cross_tenant_ingress = true
    enforcement_configured    = false
    reachability_verified     = false
  } }
}

output "network_plan" {
  description = "Declared ingress intent, not a deployed boundary or reachability result."
  value = {
    scope                  = var.scope
    environment            = var.environment
    segments               = local.tenant_segments
    ingress_matrix         = { for source in var.tenant_keys : source => { for destination in var.tenant_keys : destination => source == destination } }
    execution_enabled      = false
    enforcement_configured = false
    isolation_verified     = false
    reachability_verified  = false
  }
}
