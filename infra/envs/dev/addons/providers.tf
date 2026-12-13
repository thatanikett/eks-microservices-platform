data "terraform_remote_state" "cluster" {
  backend = "local"

  config = {
    path = "../cluster/terraform.tfstate"
  }
}

locals {
  aws_region        = data.terraform_remote_state.cluster.outputs.aws_region
  cluster_name      = data.terraform_remote_state.cluster.outputs.cluster_name
  cluster_endpoint  = data.terraform_remote_state.cluster.outputs.cluster_endpoint
  cluster_ca        = base64decode(data.terraform_remote_state.cluster.outputs.cluster_certificate_authority_data)
  oidc_provider_arn = data.terraform_remote_state.cluster.outputs.oidc_provider_arn
  oidc_provider_url = data.terraform_remote_state.cluster.outputs.oidc_provider_url
  vpc_id            = data.terraform_remote_state.cluster.outputs.vpc_id
}

provider "aws" {
  region = local.aws_region

  default_tags {
    tags = {
      Project   = "eks-microservices-platform"
      Env       = "dev"
      ManagedBy = "terraform"
    }
  }
}

provider "kubernetes" {
  host                   = local.cluster_endpoint
  cluster_ca_certificate = local.cluster_ca

  exec {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args        = ["eks", "get-token", "--cluster-name", local.cluster_name, "--region", local.aws_region]
  }
}

provider "helm" {
  kubernetes = {
    host                   = local.cluster_endpoint
    cluster_ca_certificate = local.cluster_ca

    exec = {
      api_version = "client.authentication.k8s.io/v1beta1"
      command     = "aws"
      args        = ["eks", "get-token", "--cluster-name", local.cluster_name, "--region", local.aws_region]
    }
  }
}
