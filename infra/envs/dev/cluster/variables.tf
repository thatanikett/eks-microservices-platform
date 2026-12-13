variable "aws_region" {
  description = "AWS region for the dev EKS cluster"
  type        = string
  default     = "us-east-1"
}

variable "cluster_name" {
  description = "Name of the EKS cluster"
  type        = string
  default     = "robotshop-dev"
}

variable "cluster_version" {
  description = "Kubernetes minor version (Standard Support)"
  type        = string
  default     = "1.36"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.0.0.0/16"
}

variable "cluster_endpoint_public_access_cidrs" {
  description = "CIDRs allowed to reach the public EKS API server (restrict to <my-ip>/32 in terraform.tfvars)"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "node_instance_types" {
  description = "EC2 instance types for EKS managed node group"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_desired_size" {
  description = "Desired worker node count across 3 AZs"
  type        = number
  default     = 4
}

variable "ecr_repositories" {
  description = "ECR repositories matching helm/values.yaml image.repository names"
  type        = list(string)
  default = [
    "robotshop/rs-web",
    "robotshop/rs-catalogue",
    "robotshop/rs-user",
    "robotshop/rs-cart",
    "robotshop/rs-shipping",
    "robotshop/rs-ratings",
    "robotshop/rs-payment",
    "robotshop/rs-dispatch",
    "robotshop/rs-mongodb",
    "robotshop/rs-mysql-db",
    "redis",
    "rabbitmq",
  ]
}

variable "github_repo" {
  description = "GitHub repository (owner/name) trusted by the OIDC ECR push role"
  type        = string
  default     = "thatanikett/eks-microservices-platform"
}

variable "create_github_oidc_provider" {
  description = "Create the GitHub Actions OIDC provider (set false if already present in this AWS account)"
  type        = bool
  default     = true
}

