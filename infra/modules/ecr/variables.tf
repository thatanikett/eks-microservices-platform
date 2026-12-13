variable "repositories" {
  description = "List of ECR repository names matching Helm image.repository values"
  type        = list(string)
}

variable "force_delete" {
  description = "Allow destroying non-empty ECR repositories in dev"
  type        = bool
  default     = true
}

variable "max_image_count" {
  description = "Maximum number of tagged images to retain per repository"
  type        = number
  default     = 10
}

