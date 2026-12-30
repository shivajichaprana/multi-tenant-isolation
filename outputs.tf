output "scaffold" {
  description = "Declaration context only; nothing is allocated."
  value = {
    scope              = var.scope
    environment        = var.environment
    execution_enabled  = false
    isolation_verified = false
  }
}
