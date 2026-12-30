output "model" {
  description = "Boundary declarations only; no resources or verified isolation."
  value = {
    kind               = "account-per-tenant"
    scope              = var.scope
    environment        = var.environment
    tenant_count       = length(var.tenant_keys)
    execution_enabled  = false
    isolation_verified = false
    domains = { for key in var.tenant_keys : key => {
      tenant_key       = key
      tenant_reference = "${var.scope}/${var.environment}/${key}"

      account_alias      = "${var.scope}-${var.environment}-${key}"
      boundary_intent    = "dedicated_account"
      execution_enabled  = false
      isolation_verified = false
    } }
  }
}
