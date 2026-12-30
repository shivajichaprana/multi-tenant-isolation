module "account_per_tenant" {
  source      = "./models/account-per-tenant"
  scope       = var.scope
  environment = var.environment
  tenant_keys = var.tenant_keys
}
module "namespace_per_tenant" {
  source      = "./models/namespace-per-tenant"
  scope       = var.scope
  environment = var.environment
  tenant_keys = var.tenant_keys
}
output "isolation_models" {
  description = "Both models for local comparison, not an allocation or recommendation."
  value = {
    account_per_tenant   = module.account_per_tenant.model
    namespace_per_tenant = module.namespace_per_tenant.model
    execution_enabled    = false
    isolation_verified   = false
  }
}
