provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = "eks-microservices-platform"
      Env       = "dev"
      ManagedBy = "terraform"
    }
  }
}

