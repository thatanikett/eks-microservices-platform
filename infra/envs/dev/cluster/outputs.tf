output "aws_region" {
  description = "AWS region"
  value       = var.aws_region
}

output "vpc_id" {
  description = "VPC ID"
  value       = module.vpc.vpc_id
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "Private subnet IDs"
  value       = module.vpc.private_subnet_ids
}

output "cluster_name" {
  description = "EKS cluster name"
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "EKS API server endpoint"
  value       = module.eks.cluster_endpoint
}

output "cluster_certificate_authority_data" {
  description = "Base64 CA certificate for Kubernetes/Helm providers"
  value       = module.eks.cluster_certificate_authority_data
}

output "oidc_provider_arn" {
  description = "EKS IAM OIDC provider ARN"
  value       = module.eks.oidc_provider_arn
}

output "oidc_provider_url" {
  description = "EKS IAM OIDC issuer host/path (without https://)"
  value       = module.eks.oidc_provider_url
}

output "ecr_registry_url" {
  description = "ECR registry host for Helm global.registry"
  value       = module.ecr.registry_url
}

output "ecr_repository_urls" {
  description = "Map of ECR repository names to full URLs"
  value       = module.ecr.repository_urls
}

output "update_kubeconfig_command" {
  description = "Command to configure kubectl for this cluster"
  value       = "aws eks update-kubeconfig --region ${var.aws_region} --name ${module.eks.cluster_name}"
}

output "cloudwatch_log_group_name" {
  description = "Managed CloudWatch Log Group for EKS control plane logs"
  value       = module.eks.cloudwatch_log_group_name
}

output "gha_ecr_push_role_arn" {
  description = "IAM role ARN for GitHub Actions OIDC ECR pushes (set as GitHub secret/variable AWS_ROLE_ARN)"
  value       = aws_iam_role.gha_ecr_push.arn
}

