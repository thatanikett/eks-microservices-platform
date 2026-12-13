module "vpc" {
  source = "../../../modules/vpc"

  cluster_name = var.cluster_name
  vpc_cidr     = var.vpc_cidr
  az_count     = 3
}

module "eks" {
  source = "../../../modules/eks"

  cluster_name                         = var.cluster_name
  cluster_version                      = var.cluster_version
  private_subnet_ids                   = module.vpc.private_subnet_ids
  cluster_endpoint_public_access_cidrs = var.cluster_endpoint_public_access_cidrs
  node_instance_types                  = var.node_instance_types
  node_desired_size                    = var.node_desired_size
}

module "ecr" {
  source = "../../../modules/ecr"

  repositories = var.ecr_repositories
  force_delete = true
}

