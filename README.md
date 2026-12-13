# eks-microservices-platform

Deploying a stateful polyglot microservices application on AWS EKS with Kubernetes, Helm, Terraform, and GitOps.

The focus of this repository is **Kubernetes workload engineering** — parameterized Helm packaging, `StatefulSet` EBS persistence across restarts, probe tuning, HPA autoscaling, PodDisruptionBudgets, multi-AZ topology spreading, and zero-downtime pod draining — backed by two-root Terraform infrastructure, OIDC-authenticated CI, pull-based Argo CD GitOps, and `kube-prometheus-stack` observability.

> **Project status:** Platform build is implemented through **Phase 10** (infrastructure, Helm HA/HPA/PDB, CI-to-GitOps pipeline, and monitoring). **Phases 11–13** (documented chaos/failure drills, Pod Security hardening pass, and walkthrough demo) are tracked in [plan.md](plan.md) and listed under [Known Limitations](#known-limitations--current-gaps).

---

## What This Demonstrates

- **Hand-written Helm chart ([helm/](helm/)):** Single `services.yaml` range template generating 8 stateless microservices, paired with dedicated `StatefulSet` templates for MongoDB, MySQL, Redis, and RabbitMQ, plus conditional `HorizontalPodAutoscaler`, `PodDisruptionBudget`, and AWS ALB `Ingress` manifests.
- **Stateful storage & runtime debugging on Kubernetes:** AZ-bound `gp3` EBS volumes via `WaitForFirstConsumer`, explicit mount alignment (`/data` for custom MySQL `my.cnf`, `/data/db` for MongoDB, `/data` with AOF for Redis), `RLIMIT_NOFILE` (`ulimit -n 1024`) mitigation preventing MySQL 5.7 startup OOMKills, and decoupled liveness/readiness/startup probes for slow-seeding dependencies ([docs/troubleshooting-log.md](docs/troubleshooting-log.md)).
- **Availability & zero-downtime rollouts:** `HPA v2` on `web`, `cart`, and `catalogue` (`2–5` replicas at `70%` CPU, omitting `replicas` in Deployments so Argo CD `selfHeal` never fights HPA), `minAvailable: 1` PDBs across all 8 services, zone/node `topologySpreadConstraints`, `preStop` sleep hooks (`15s` on `web`, `5s` on APIs), and `30s` ALB target deregistration delay.
- **Two-root Terraform IaC ([infra/](infra/)):** Separates AWS foundation (`cluster/`) from Kubernetes/Helm add-ons (`addons/`) to eliminate provider-bootstrap races. Provisions a 3-AZ VPC with public/private subnets, single dev NAT Gateway, EKS `1.36` AL2023 `x86_64` managed nodes (`maxPods: 110` via VPC CNI prefix delegation + IMDSv2), IRSA roles (`ebs-csi-driver`, `aws-load-balancer-controller`), 12 immutable ECR repositories, and GitHub Actions OIDC trust.
- **CI-to-GitOps handoff ([.github/workflows/](.github/workflows/), [gitops/](gitops/)):** Path-filtered matrix builds in GitHub Actions assume an AWS IAM role via OIDC (no static AWS keys), push `sha-<7>` images to ECR, scan with Trivy, and bump `helm/values-dev.yaml` with `[skip ci]`. Argo CD polls every `60s` via a read-only SSH Deploy Key and reconciles the cluster.
- **Lightweight observability:** Multi-source Argo CD `Application` deploying `kube-prometheus-stack` with bounded memory, `12h` / `2GB` Prometheus retention, disabled AWS-managed control-plane targets, Grafana secret-drift ignores, and 2 custom alerts (`RobotshopHPAMaxedOut`, `RobotshopPodNotReady`).

---

## Architecture (Divided by Level)

The architecture is split into four focused levels so infrastructure boundaries, Kubernetes control loops, CI/GitOps delivery, and microservice dependencies can be read independently. All four diagrams are generated with official vendor icons via [docs/diagrams/generate.py](docs/diagrams/generate.py).

### Level 1: AWS Network & EKS Compute Boundary

![Level 1: AWS Network and EKS Compute Boundary](docs/images/level1-aws-eks-network.png)

### Level 2: Kubernetes Namespaces, Add-ons & Ownership

No Kubernetes object is managed by both Terraform and Argo CD:
- **Terraform (`infra/envs/dev/cluster` + `addons`)** owns all AWS resources and cluster bootstrap add-ons (`gp3` `StorageClass`, `aws-load-balancer-controller`, `metrics-server`, `argocd`).
- **Argo CD (`gitops/`)** owns in-cluster workloads and observability ([robotshop.yaml](gitops/apps/robotshop.yaml), [kube-prometheus-stack.yaml](gitops/apps/kube-prometheus-stack.yaml)) via `root-app.yaml`.

![Level 2: Kubernetes Namespaces, Add-ons and Ownership](docs/images/level2-k8s-platform.png)

### Level 3: CI/CD & GitOps Delivery Flow

1. **PR validation:** [chart-ci.yml](.github/workflows/chart-ci.yml) runs `helm lint` and `helm template` across `values.yaml` (Kind) and `values-dev.yaml` (EKS) when `helm/**` or `gitops/**` change; [terraform-ci.yml](.github/workflows/terraform-ci.yml) runs `terraform fmt -check -recursive infra` and `terraform validate` on both roots when `infra/**` changes.
2. **Build, scan & GitOps tag bump ([images.yml](.github/workflows/images.yml)):** Pushing to `main` under `services/**` triggers `dorny/paths-filter@v3` so only changed services rebuild (or `workflow_dispatch` for `all`/single service). GitHub Actions assumes `robotshop-dev-gha-ecr-push` via OIDC ([github_oidc.tf](infra/envs/dev/cluster/github_oidc.tf)), pushes `sha-<short-sha>` to ECR, runs a non-blocking Trivy `HIGH,CRITICAL` scan (`exit-code: 0`), and commits the new tag to [helm/values-dev.yaml](helm/values-dev.yaml) via `yq` with `[skip ci]` under `concurrency: images-${{ github.ref }}`.
3. **Cluster sync:** Argo CD polls `main` every `60s` (`timeout.reconciliation: 60s`) via read-only SSH Deploy Key and rolls updates while respecting `PDB`, `preStop` sleep hooks, and ALB `30s` deregistration delay.

![Level 3: CI/CD and GitOps Delivery Flow](docs/images/level3-cicd-gitops.png)

### Level 4: Application Microservices & Data Tier

Robot Shop (`instana/robot-shop`, Apache-2.0) runs inside namespace `robotshop`. All 10 application and database images were modernized in [services/](services/) (details in [services/README.md](services/README.md)): removing proprietary Instana build-key requirements in `web`, upgrading EOL base images, adding SPA `try_files` routing, and fixing Express error handling in `user`.

![Level 4: Application Microservices and Stateful Data Tier](docs/images/level4-microservices-data.png)

### Kubernetes Workload & Resilience Profile (`values-dev.yaml`)

| Component | Kind | Replicas / Scaling | Storage / Mount | Key Resilience & Memory Controls |
| :--- | :--- | :--- | :--- | :--- |
| `web`, `cart`, `catalogue` | `Deployment` + `HPA` + `PDB` | `2–5` (`70%` CPU, `120s` scale-down window) | Stateless | `minAvailable: 1` PDB, zone/node spread, `preStop` sleep (`15s` web, `5s` APIs), `terminationGracePeriodSeconds: 30` (`web`) |
| `user`, `shipping`, `ratings`, `payment` | `Deployment` + `PDB` | `2` fixed | Stateless | `minAvailable: 1` PDB, zone/node spread, `preStop` sleep `5s`; `shipping` JVM `-Xmx768m` in `1024Mi` limit; `ratings` split liveness (`/server-status`) vs readiness (`/_health`) |
| `dispatch` | `Deployment` + `PDB` | `2` fixed (no Service) | Stateless | `minAvailable: 1` PDB, zone/node spread, Go static binary consumer |
| `mongodb` | `StatefulSet` | `1` | `5Gi` `gp3` at `/data/db` | `--wiredTigerCacheSizeGB 0.25`, `mongosh` startup/readiness, TCP liveness (`27017`), auto-seeds `catalogue` + `users` on empty dir |
| `mysql` | `StatefulSet` | `1` | `5Gi` `gp3` at `/data` | `ulimit -n 1024` wrapper preventing MySQL 5.7 `RLIMIT_NOFILE` OOMKill, `--innodb_buffer_pool_size=256M`, `--performance_schema=OFF`, `160s` startup probe window for ~16 MB `cities` SQL import |
| `redis` | `StatefulSet` | `1` | `1Gi` `gp3` at `/data` | `--appendonly yes` AOF persistence for live cart sessions & anonymous counters, `redis-cli ping` probes |
| `rabbitmq` | `StatefulSet` | `1` | `2Gi` `gp3` at `/var/lib/rabbitmq` | `rabbitmq-diagnostics -q ping` startup/readiness, TCP liveness (`5672`), `384Mi` memory limit |

---

## Tech Stack

| Layer | Technology / Versions | Where Configured |
| :--- | :--- | :--- |
| Cloud & Compute | AWS EKS `1.36`, AL2023 `x86_64` (`t3.medium`), VPC (3 AZs, single NAT) | [infra/modules/vpc](infra/modules/vpc), [infra/modules/eks](infra/modules/eks) |
| Storage & Registry | AWS EBS CSI Driver (`gp3`, `WaitForFirstConsumer`), Amazon ECR (12 immutable repos) | [infra/modules/ecr](infra/modules/ecr), [infra/envs/dev/addons/main.tf](infra/envs/dev/addons/main.tf) |
| Ingress & Scaling | AWS Load Balancer Controller `v3.7.1`, `metrics-server` `v3.14.0`, HPA `v2`, PDB `v1` | [infra/envs/dev/addons/variables.tf](infra/envs/dev/addons/variables.tf), [helm/templates](helm/templates) |
| IaC & Packaging | Terraform `>= 1.9, < 2.0` (`aws ~> 6.0`, `kubernetes ~> 2.35`, `helm ~> 3.0`), Helm `v3` | [infra/envs/dev/cluster/versions.tf](infra/envs/dev/cluster/versions.tf), [helm/Chart.yaml](helm/Chart.yaml) |
| GitOps & CI | Argo CD chart `10.20.9` (App-of-Apps), GitHub Actions (OIDC, Buildx, Trivy `v0.36.0`, `yq`) | [gitops/](gitops/), [.github/workflows/](.github/workflows/) |
| Monitoring | `kube-prometheus-stack` `96.2.1` (Prometheus, Grafana, Alertmanager, 2 custom rules) | [gitops/apps/kube-prometheus-stack.yaml](gitops/apps/kube-prometheus-stack.yaml) |
| Workload Runtimes | Nginx `1.27`, Node.js `18`, Java `8` (Spring Boot `2.3`), PHP `8.2`, Python `3.11`, Go `1.22`, MongoDB `5.0`, MySQL `5.7`, Redis `7`, RabbitMQ `3.12` | [services/](services/), [services/README.md](services/README.md) |

---

## Key Engineering Decisions

Architecture Decision Records in [docs/decisions/](docs/decisions/):

| ADR | Decision Summary |
| :--- | :--- |
| [0001](docs/decisions/0001-own-helm-chart-vs-upstream.md) | **Custom DRY Helm chart vs. upstream chart / Kustomize:** One `services.yaml` loop for 8 stateless services with `values.yaml` (Kind) vs `values-dev.yaml` (EKS). |
| [0002](docs/decisions/0002-statefulsets-for-mongodb-and-mysql.md) | **Single-replica `StatefulSet`s + EBS PVCs in dev:** Demonstrates `WaitForFirstConsumer`, stable pod identity, and AZ pinning without RDS/DocumentDB costs; explicitly documents single-AZ availability trade-offs. *(Extended to Redis & RabbitMQ in Phase 9.)* |
| [0003](docs/decisions/0003-why-eks-over-alternatives.md) | **Amazon EKS over ECS / self-managed Kubernetes / EC2:** Needed for StatefulSets, EBS CSI, IRSA, ALB IP-target Ingress, and Helm/Argo CD portability. |
| [0004](docs/decisions/0004-private-subnets-and-single-nat.md) | **Private worker subnets across 3 AZs + single NAT Gateway:** Preserves production network isolation while cutting fixed NAT hourly cost by 67% in `dev`. |

Additional architectural choices implemented in code (ADRs pending in Phase 13):
- **Two-root Terraform state (`cluster/` + `addons/`):** Prevents configuring `kubernetes`/`helm` providers in the same state that creates the EKS API server.
- **VPC CNI prefix delegation + `maxPods: 110`:** Default `t3.medium` ENI allocation caps pods at 17 per node; enabling `ENABLE_PREFIX_DELEGATION=true` with an AL2023 `NodeConfig` Launch Template prevents IP exhaustion with HA replicas and `kube-prometheus-stack`.
- **100% modernized image builds for all 10 Robot Shop services:** Eliminates commercial Instana key requirements and EOL OS/toolchain breakages while mirroring only `redis` and `rabbitmq` into ECR.

---

## Reproduce & Tear Down

### Prerequisites

- Tools: `terraform` (`>= 1.9`), `kubectl`, `helm`, `aws` CLI (authenticated), `docker` (with `buildx`), `git`. Optional for local testing: `kind`.
- AWS account on a paid plan with an **AWS Budgets** billing alert configured.
- Fork/clone note: [gitops/bootstrap/root-app.yaml](gitops/bootstrap/root-app.yaml), [gitops/apps/](gitops/apps/), [scripts/create-argocd-repo-secret.sh](scripts/create-argocd-repo-secret.sh), and `github_repo` in [infra/envs/dev/cluster/variables.tf](infra/envs/dev/cluster/variables.tf) point to `thatanikett/eks-microservices-platform` and account registry `621176505919` in [helm/values-dev.yaml](helm/values-dev.yaml). Update those references to match your own repo and AWS account before deploying.

### Option A: AWS EKS Deployment

1. **Validate manifests and formatting:**
   ```bash
   make lint
   ```

2. **Optional — lock down EKS API public access & node count:**
   ```bash
   cp infra/envs/dev/cluster/terraform.tfvars.example infra/envs/dev/cluster/terraform.tfvars
   # Edit cluster_endpoint_public_access_cidrs = ["<your-ip>/32"]
   ```
   *(Optionally set `alb.ingress.kubernetes.io/inbound-cidrs` in [helm/values-dev.yaml](helm/values-dev.yaml) to restrict storefront HTTP access.)*

3. **Provision VPC, EKS cluster, ECR repos, and GitHub OIDC role (~15–20 min):**
   ```bash
   make cluster-up
   $(terraform -chdir=infra/envs/dev/cluster output -raw update_kubeconfig_command)
   kubectl get nodes
   ```

4. **Build and push all 12 images to ECR** (update `global.registry` in [helm/values-dev.yaml](helm/values-dev.yaml) to match `ecr_registry_url` if deploying to your own AWS account):
   ```bash
   make push-images
   ```
   *(After initial setup, set GitHub Actions secret `AWS_ROLE_ARN` from `terraform -chdir=infra/envs/dev/cluster output -raw gha_ecr_push_role_arn` so pushes to `services/**` automate step 4.)*

5. **Install cluster add-ons (`gp3` StorageClass, ALB Controller, `metrics-server`, Argo CD):**
   ```bash
   make addons-up
   ```

6. **Configure Argo CD read-only SSH Deploy Key & bootstrap GitOps:**
   Generate `~/.ssh/argocd_eks_microservices_ed25519` once (see [gitops/README.md](gitops/README.md)), register the public key on GitHub with **Allow write access** unchecked, then run:
   ```bash
   make gitops-up
   kubectl get applications -n argocd -w
   kubectl get pods -n robotshop -w
   ```

7. **Verify the storefront, Argo CD, and Grafana:**
   ```bash
   # Storefront ALB URL
   kubectl get ingress -n robotshop

   # Argo CD UI -> http://localhost:8081 (user: admin)
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
   kubectl port-forward svc/argocd-server -n argocd 8081:80

   # Grafana UI -> http://localhost:3000 (user: admin)
   kubectl -n monitoring get secret kube-prometheus-stack-grafana -o jsonpath="{.data.admin-password}" | base64 -d; echo
   kubectl port-forward svc/kube-prometheus-stack-grafana -n monitoring 3000:80
   ```

### Option B: Local Kind Quickstart (Zero AWS Cost)

```bash
kind create cluster --config kind-config.yaml
docker update --restart=no --memory=6g --memory-swap=6g robotshop-control-plane
docker compose build
./scripts/load-images-to-kind.sh
helm install robotshop ./helm --namespace robotshop --create-namespace
kubectl get pods -n robotshop -w
# Open http://localhost:8080 (NodePort 30080 -> 8080)
```
See [helm/README.md](helm/README.md#4-local-deployment-on-kind) for local Kind memory safety notes before testing.

### Clean Teardown (Required to Stop AWS Billing)

Never run `terraform destroy` directly while Argo CD, ALB Ingresses, or EBS PVCs exist — orphaned AWS load balancers and volumes hang teardown and incur hourly charges. Use:

```bash
make down
make verify-destroyed
```

`make down` executes [scripts/pre-destroy.sh](scripts/pre-destroy.sh) (deletes Argo `root`/`robotshop` apps, Ingresses, Helm releases, and PVCs), destroys `addons/` then `cluster/`, and [scripts/verify-destroyed.sh](scripts/verify-destroyed.sh) audits for leftover ALBs, unattached EBS volumes, NAT Gateways, unassociated Elastic IPs, and EKS CloudWatch log groups.

### Estimated AWS Cost (`us-east-1` Dev Session)

| Resource | Est. Hourly Rate | Notes |
| :--- | :--- | :--- |
| EKS Control Plane | `$0.10/hr` | Fixed while cluster exists |
| Worker Nodes (`t3.medium` x 3–4) | `$0.125–$0.166/hr` | `$0.0416/hr` per node |
| Single NAT Gateway | `$0.045/hr` | Plus `$0.045/GB` data processed |
| Application Load Balancer | `$0.0225/hr` | Plus LCU charges under load |
| EBS `gp3` (`103–133 GiB` total) | `~$0.011–$0.015/hr` | Node roots (`30 GiB`/node) + 4 PVCs (`13 GiB`) |
| **Total while running** | **`~$0.30–$0.35/hr`** | **~`$0.90–$1.05` per 3-hour session** (plus negligible ECR/CloudWatch logs) |

---

## Known Limitations & Current Gaps

- **Phase 11–13 items pending:** Failure/chaos drills (`docs/drills/`), Load test HPA evidence (`tests/load/`), `docs/security.md`, operational runbooks, and walkthrough demo video are not completed yet.
- **Durability != High Availability on databases:** `mongodb`, `mysql`, `redis`, and `rabbitmq` run as single-replica `StatefulSet`s on AZ-pinned EBS volumes. Data survives pod restarts, but a pod restart causes brief downtime and an AZ outage blocks rescheduling indefinitely because EBS volumes cannot cross Availability Zones. Production would replace them with Multi-AZ RDS/DocumentDB or operator-managed replicated clusters.
- **Dev-grade secrets & credentials:** Upstream hardcoded database/application defaults remain in [helm/values.yaml](helm/values.yaml); External Secrets Operator / AWS Secrets Manager integration is deferred to the security pass.
- **Open default ingress CIDRs:** `cluster_endpoint_public_access_cidrs` defaults to `0.0.0.0/0` in Terraform variables and `alb.ingress.kubernetes.io/inbound-cidrs` is commented out in `values-dev.yaml` unless restricted per session.
- **Non-blocking vulnerability scanning:** `images.yml` runs Trivy with `exit-code: "0"` because upstream `mysql:5.7`, `mongo:5`, and Java 8 base images contain unpatched OS/runtime CVEs.
- **Single-NAT egress SPOF & local Terraform state:** Outbound node traffic routes through one NAT Gateway in AZ 0 to save cost, and Terraform state is local (`terraform.tfstate`, gitignored) rather than remote S3 locking.
- **Dev environment only:** No `staging`/`prod` promotion pipeline; `force_delete = true` is set on ECR repositories for clean dev teardown.

---

## Repository Layout

| Path | Contents | Docs |
| :--- | :--- | :--- |
| [helm/](helm/) | Hand-written `robotshop` Helm chart (`values.yaml` for Kind, `values-dev.yaml` for EKS) | [helm/README.md](helm/README.md) |
| [infra/](infra/) | Two-root Terraform (`cluster/` + `addons/`) and reusable `vpc`, `eks`, `ecr` modules | [infra/README.md](infra/README.md) |
| [gitops/](gitops/) | Argo CD `root-app`, `robotshop`, and multi-source `kube-prometheus-stack` manifests | [gitops/README.md](gitops/README.md) |
| [services/](services/) | Modernized source + Dockerfiles for 10 Robot Shop services and `docker-compose.yaml` | [services/README.md](services/README.md) |
| [.github/workflows/](.github/workflows/) | `images.yml` (OIDC + ECR + tag bump), `chart-ci.yml`, `terraform-ci.yml` | [images.yml](.github/workflows/images.yml) |
| [scripts/](scripts/) | `push-images-to-ecr.sh`, `load-images-to-kind.sh`, `create-argocd-repo-secret.sh`, `pre-destroy.sh`, `verify-destroyed.sh` | [Makefile](Makefile) |
| [docs/](docs/) | Architecture notes, ADRs (`0001`–`0004`), diagram generator ([docs/diagrams/generate.py](docs/diagrams/generate.py)) & PNGs, troubleshooting log, teammate guide | [docs/architecture.md](docs/architecture.md), [docs/troubleshooting-log.md](docs/troubleshooting-log.md), [docs/teammate-study-guide.pdf](docs/teammate-study-guide.pdf) |

---

## Credits

Workload adapted from **Stan's Robot Shop** ([instana/robot-shop](https://github.com/instana/robot-shop), Apache License 2.0). See [LICENSE](LICENSE) and [ATTRIBUTION.md](ATTRIBUTION.md) for license terms and upstream modifications.
