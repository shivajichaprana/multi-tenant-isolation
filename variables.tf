variable "scope" {
  description = "Synthetic nonproduction naming scope."
  type        = string
  default     = "preview"
  nullable    = false
  validation {
    condition     = length(var.scope) >= 1 && length(var.scope) <= 12 && can(regex("^[a-z][a-z0-9]*(-[a-z0-9]+)*$", var.scope)) && !contains(["prod", "production", "live"], var.scope)
    error_message = "Use a bounded canonical nonproduction scope alias."
  }
}
variable "environment" {
  description = "Declared nonproduction environment."
  type        = string
  default     = "sandbox"
  nullable    = false
  validation {
    condition     = contains(["sandbox", "development", "test"], var.environment)
    error_message = "Use sandbox, development or test."
  }
}
