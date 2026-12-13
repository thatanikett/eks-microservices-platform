output "repository_urls" {
  description = "Map of repository name to full ECR repository URL"
  value       = { for k, r in aws_ecr_repository.this : k => r.repository_url }
}

output "repository_arns" {
  description = "List of ECR repository ARNs for scoped IAM push policies"
  value       = [for r in aws_ecr_repository.this : r.arn]
}

output "registry_url" {
  description = "ECR registry host (without repository suffix) for Helm global.registry"
  value       = length(aws_ecr_repository.this) > 0 ? split("/", values(aws_ecr_repository.this)[0].repository_url)[0] : ""
}

