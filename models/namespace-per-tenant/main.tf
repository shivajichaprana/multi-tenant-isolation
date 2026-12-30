output "model" {
  description = "Boundary declarations only; no resources or verified isolation."
  value = {
    kind               = "namespace-per-tenant"
    scope              = var.scope
    environment        = var.environment
    tenant_count       = length(var.tenant_keys)
    execution_enabled  = false
    isolation_verified = false
    domains = { for key in var.tenant_keys : key => {
      tenant_key       = key
      tenant_reference = "${var.scope}/${var.environment}/${key}"

      cluster_alias      = "${var.scope}-${var.environment}-shared"
      namespace_alias    = "${var.scope}-${var.environment}-${key}"
      boundary_intent    = "namespace_in_shared_cluster"
      execution_enabled  = false
      isolation_verified = false
    } }
  }
}
