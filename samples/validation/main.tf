terraform {
  required_version = ">= 1.5.0"
}

variable "unused_name" {
  type = string
  default = "demo"
}

output "broken_reference" {
  value = var.missing_name
}
