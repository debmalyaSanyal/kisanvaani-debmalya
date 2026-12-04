terraform {
  required_version = ">= 1.5.0"
}

# Provider-neutral placeholder: choose AWS/Azure/GCP after deployment target is agreed.
# The hackathon asks for deployable Terraform, not an actual cloud deployment.
variable "project_name" {
  type    = string
  default = "kisanvaani"
}

output "project_name" {
  value = var.project_name
}
