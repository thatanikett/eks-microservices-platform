terraform {
  required_version = ">= 1.9, < 2.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  # Using local state in dev to avoid bootstrap chicken-and-egg complexity.
  # Uncomment to switch to a pre-created S3 bucket later:
  # backend "s3" {
  #   bucket       = "<your-tf-state-bucket>"
  #   key          = "dev/cluster/terraform.tfstate"
  #   region       = "us-east-1"
  #   use_lockfile = true
  #   encrypt      = true
  # }
}

