variable "cluster_name" {
  description = "EKS cluster name"
  type        = string
}

variable "cluster_version" {
  description = "Kubernetes version for EKS control plane (keep in standard support window)"
  type        = string
  default     = "1.36"
}

variable "private_subnet_ids" {
  description = "Private subnet IDs across 3 AZs for EKS nodes and ENIs"
  type        = list(string)
}

variable "cluster_endpoint_public_access_cidrs" {
  description = "CIDRs allowed to reach the public EKS API endpoint"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "enabled_cluster_log_types" {
  description = "Control plane log types streamed to the Terraform-managed CloudWatch Log Group"
  type        = list(string)
  default     = ["api", "audit", "authenticator"]
}

variable "log_retention_days" {
  description = "Retention period (in days) for the EKS control plane CloudWatch Log Group"
  type        = number
  default     = 7
}

variable "node_instance_types" {
  description = "EC2 instance types for the managed node group (x86_64)"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "node_disk_size" {
  description = "Root volume size in GiB per worker node"
  type        = number
  default     = 30
}

variable "node_desired_size" {
  description = "Desired number of worker nodes"
  type        = number
  default     = 3
}

variable "node_min_size" {
  description = "Minimum number of worker nodes"
  type        = number
  default     = 3
}

variable "node_max_size" {
  description = "Maximum number of worker nodes"
  type        = number
  default     = 5
}

