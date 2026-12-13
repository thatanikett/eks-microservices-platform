# Infrastructure (Terraform)

Two-root Terraform setup provisioning the AWS foundation (`cluster/`) separately from Kubernetes/Helm add-ons (`addons/`). Splitting the two roots avoids configuring `kubernetes` and `helm` providers in the same state that creates the EKS cluster.

## Layout

```text
infra/
├── README.md
├── modules/
│   ├── vpc/               # 3-AZ VPC, public + private subnets, single NAT gateway, ALB tags
│   ├── eks/               # EKS 1.36 cluster, OIDC provider, AL2023 x86 node group, EBS CSI IRSA, CloudWatch logs, core add-ons
│   └── ecr/               # 12 immutable ECR repositories + lifecycle cleanup
└── envs/dev/
    ├── cluster/           # Root 1: VPC, EKS, ECR
    └── addons/            # Root 2: gp3 StorageClass, ALB Controller (IRSA), metrics-server, Argo CD
```

## Prerequisites

1. AWS CLI authenticated (`aws sts get-caller-identity`).
2. Account on **Paid plan** (credits apply first) with an **AWS Budgets** alert configured.
3. Optional: copy `terraform.tfvars.example` to `terraform.tfvars` in `infra/envs/dev/cluster/` and restrict `cluster_endpoint_public_access_cidrs` to `<your-ip>/32`.

## Apply Order

### 1. Cluster Foundation (`envs/dev/cluster`)

```bash
cd infra/envs/dev/cluster
terraform init
terraform plan
terraform apply
```

Configure `kubectl` and verify 3 Ready nodes:

```bash
$(terraform output -raw update_kubeconfig_command)
kubectl get nodes
```

### 2. Cluster Add-ons (`envs/dev/addons`, Phase 5)

`addons/` reads outputs directly from `../cluster/terraform.tfstate`:

```bash
cd infra/envs/dev/addons
terraform init
terraform plan
terraform apply
```

## Key Outputs (`envs/dev/cluster`)

| Output | Purpose |
| --- | --- |
| `ecr_registry_url` | Registry host for `helm/values-dev.yaml` (`global.registry`) and `scripts/push-images-to-ecr.sh` |
| `ecr_repository_urls` | Map of all 12 ECR repository URLs |
| `cloudwatch_log_group_name` | Terraform-managed `/aws/eks/<cluster>/cluster` log group (7-day retention) |
| `oidc_provider_arn` / `oidc_provider_url` | Used by `addons/` for ALB Controller IRSA |
| `update_kubeconfig_command` | Configures local `~/.kube/config` |

## Cost & Destroy Order

Running `cluster/` costs `~$0.29/hr` (`~$0.31/hr` once ALB is active). Always tear down in reverse order:

```bash
# 1. Remove Kubernetes Ingresses (ALB) and PVCs (EBS volumes)
./scripts/pre-destroy.sh

# 2. Destroy addons root first, then cluster root
terraform -chdir=infra/envs/dev/addons destroy
terraform -chdir=infra/envs/dev/cluster destroy

# 3. Verify zero billable leftovers (ALBs, EBS, EIPs, NAT, CloudWatch log group)
./scripts/verify-destroyed.sh
```
