# eks-microservices-platform: Project Plan

Deploying a multi-service microservices application, with databases, a cache and a message queue, on AWS EKS using Kubernetes and Helm.

**Main focus:** Kubernetes deployment of microservices. That means workload design (Deployments, StatefulSets, Services, Ingress), stateful data, configuration and secrets, scaling, availability and failure behaviour.

**Supporting tooling (kept at working depth, not the headline):** Terraform (infrastructure), Argo CD (GitOps delivery), GitHub Actions (CI), Prometheus and Grafana (basic monitoring).

**Names:**

| Item               | Value                                                                                                                                                                |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Repo name          | `eks-microservices-platform`                                                                                                                                      |
| README title    | Deploying a stateful microservices application on AWS EKS with Kubernetes, Helm and Terraform                                                                        |
| GitHub description | Stateful microservices (MongoDB, MySQL, Redis, RabbitMQ) on AWS EKS: hand-written Helm chart, Terraform infrastructure, Argo CD delivery, documented failure drills. |

Workload: Robot Shop (Instana, Apache-2.0, archived). It is the workload, not the project. The project is how it is deployed and run on Kubernetes.

---

## 1. Goal, non-goals, done

**Goal.** Deploy a large microservices app with databases, a cache and a message queue on EKS, using Kubernetes manifests, a Helm chart and infrastructure code that I wrote and can explain line by line. The depth of effort goes into the Kubernetes deployment of the microservices.

**Depth guide (where to spend time):**

| Depth             | Areas                                                                                                                                                                      | Phases         |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Deep (main focus) | Kubernetes workload design: Deployments, StatefulSets, Services, Ingress, probes, resources, config and secrets, HPA, PDB, zone spread, persistent storage, failure drills | 1, 2, 6, 9, 11 |
| Working           | Terraform (VPC, EKS, ECR, IAM), image build and mirror pipeline                                                                                                            | 3, 4, 5        |
| Basic             | Argo CD GitOps, CI handoff, Prometheus and Grafana defaults, security pass                                                                                                 | 7, 8, 10, 12   |

**Non-goals (deliberately cut so the project gets finished):**

- SLOs, burn-rate alerts, Loki, Tempo, OpenTelemetry
- Karpenter, service mesh
- RDS or other managed data stores (stretch only)
- A production environment (`dev` only)

**Done means (all true):**

- [ ] `make up` from a fresh clone builds the platform using only the README
- [ ] The store works end to end: browse, add to cart, checkout, payment, dispatch
- [ ] Databases survive a pod restart (data persists)
- [ ] A change in Git reaches the cluster with no manual step
- [ ] 3+ drills documented with evidence
- [ ] `make down` leaves no billable resources
- [ ] I can answer every question in section 16 from my own docs

---

## 2. Ground rules (defensibility)

1. Write each manifest, template and Terraform resource myself first. Compare with the upstream chart or a community module afterwards, and record the differences.
2. No line I cannot explain. Test: delete a field and predict what breaks.
3. If AI is used, use it to review, explain or debug. Do not paste output I cannot explain.
4. Predict before running: write down what I expect, then compare.
5. Every decision gets an ADR (half a page). Every breakage gets a troubleshooting log entry.
6. Publish `v0.1` early. Do not polish before something works.
7. Time-box each phase. If a phase overruns by 2x, cut scope using section 18.

---

## 3. Decisions locked in

| Area            | Decision                                                                                                                                      |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Workload        | Robot Shop, services copied into `services/`. Upstream `.git`, `helm/`, `K8s/`, `DCOS/` and other orchestrator folders removed. LICENSE kept. |
| Cloud           | AWS, one region, `dev` environment only                                                                                                       |
| IaC             | Terraform, raw resources for VPC and EKS (community modules used only for comparison)                                                         |
| Cluster         | EKS, managed node group, x86 nodes (upstream has limited ARM support), 3 nodes across 3 AZs to start, sizes adjusted from measured requests   |
| Packaging       | My own Helm chart for Robot Shop. Third-party add-ons via their official charts.                                                              |
| Delivery        | GitHub Actions for CI, Argo CD for CD (pull-based GitOps)                                                                                     |
| Images          | Build all 10 Robot Shop images (including `web`, `mongo`, `mysql`) from modernized source Dockerfiles in `services/`; mirror only stock `redis` and `rabbitmq` images into private ECR. For Kind, load local images via `scripts/load-images-to-kind.sh`. |
| Data tier       | In-cluster StatefulSets with EBS PVCs (MongoDB, MySQL). Redis and RabbitMQ in-cluster.                                                        |
| Exposure        | One ALB Ingress to `web`,. HTTPS and custom domain are stretch.                                                           |
| Monitoring      | kube-prometheus-stack, default dashboards and rules, 2 custom alerts max                                                                      |
| Terraform apply | Run locally by me. CI runs plan only.                                                                                                         |
| Repo            | Private monorepo (Argo CD clones via read-only SSH Deploy Key Secret) |

---

## 4. Architecture

```
Developer ── git push ──▶ GitHub repo (monorepo)
                              │
          ┌───────────────────┴────────────────────┐
          ▼                                        ▼
   GitHub Actions (CI)                      Argo CD (in cluster)
   OIDC ─▶ AWS role                         polls repo, renders Helm,
   build ─▶ scan ─▶ ECR                     syncs cluster to Git
   commits new image tag to Git ──────────▶ helm/values-dev.yaml
                                                   │
AWS ───────────────────────────────────────────────▼───────────────
 VPC (3 AZ): public subnets (ALB, NAT) / private subnets (nodes)
 EKS ── namespace robotshop:
          web ─▶ catalogue, user, cart, shipping, payment, ratings
          dispatch ◀─ RabbitMQ ◀─ payment
          data: MongoDB (PVC), MySQL (PVC), Redis, RabbitMQ
        namespace argocd, monitoring, kube-system (ALB controller, EBS CSI)
 ECR (private images)   S3 (Terraform state)   ALB (Ingress)
```

Terraform owns AWS resources and the first bootstrap of the cluster add-ons. Argo CD owns in-cluster state after that. No object is managed by both.

---

## 5. Repo structure

```
eks-microservices-platform/
├── README.md                    # front door (outline in section 13)
├── plan.md                      # this file
├── LICENSE                      # Apache-2.0 from upstream, kept
├── ATTRIBUTION.md               # upstream URL, commit hash, what was changed
├── Makefile                     # up / down / plan / lint / secrets / load-test / verify-destroyed
├── .pre-commit-config.yaml      # terraform fmt, tflint, gitleaks, yamllint
├── .gitignore                   # *.tfstate, .terraform/, *.tfvars, kubeconfig
├── docs/
│   ├── architecture.md          # diagrams, request flow, service dependency table
│   ├── decisions/               # ADRs: 0001-*.md ...
│   ├── runbooks/                # bring-up.md, tear-down.md, rollback.md, rotate-secret.md
│   ├── drills/                  # one file per drill with evidence
│   ├── troubleshooting-log.md   # symptom, cause, fix. Append every time.
│   ├── security.md              # what is protected, what is not, known gaps
│   ├── cost.md                  # hourly cost per component, per-session cost
│   └── images/                  # diagrams, screenshots
├── services/
│   ├── README.md                # what is upstream, what I changed
│   ├── docker-compose.yml       # upstream, kept as the app spec
│   └── <cart|catalogue|user|payment|shipping|ratings|dispatch|web|mongo|mysql|load-gen>/
├── infra/
│   ├── README.md                # prerequisites, apply order, variables
│   ├── bootstrap/               # S3 state bucket, GitHub OIDC provider, CI roles
│   ├── modules/
│   │   ├── vpc/                 # 3 AZ, public + private subnets, single NAT (dev)
│   │   ├── eks/                 # cluster, node group, OIDC provider, managed add-ons
│   │   ├── ecr/                 # repos per service, lifecycle policy, immutable tags
│   │   └── irsa/                # reusable IAM role for a service account
│   └── envs/dev/
│       ├── cluster/             # VPC, EKS, ECR, IRSA roles (own state)
│       └── addons/              # helm_release: ALB controller, Argo CD, root app (own state)
├── helm/
│   ├── README.md                # chart design, values reference, decisions
│   ├── Chart.yaml
│   ├── values.yaml              # defaults (Kind testing with local images)
│   ├── values-dev.yaml          # EKS overrides: ECR image repo, tags, ALB ingress, gp3 storage
│   └── templates/
│       ├── _helpers.tpl
│       ├── services.yaml
│       ├── mongodb.yaml
│       ├── mysql.yaml
│       ├── redis.yaml
│       ├── rabbitmq.yaml
│       ├── configmap.yaml
│       └── ingress.yaml
├── gitops/
│   ├── README.md                # how Argo is wired, sync flow, how to add an app
│   ├── bootstrap/               # root Application + child Application manifests (App of Apps)
│   └── platform/                # values per add-on: metrics-server/, kube-prometheus-stack/
├── tests/
│   ├── load/                    # Locust config/scripts
│   └── drills/                  # scripts: kill-pod, drain-node, bad-rollout
├── scripts/
│   ├── pre-destroy.sh           # remove Ingress + PVCs so AWS resources are released
│   ├── verify-destroyed.sh      # list leftover billable resources
│   └── create-secrets.sh        # create k8s Secrets (not stored in Git)
└── .github/workflows/
    ├── images.yml               # build/mirror, scan, push, bump tag
    ├── terraform-plan.yml       # fmt, validate, tflint, checkov, plan
    └── chart-ci.yml             # helm lint, helm template, kubeconform
```

**Note on the earlier tree:** Kustomize `base/` and `overlays/` are replaced by a Helm `chart/` with values files, and `envs/dev` is split into `cluster/` and `addons/` (see section 9).

**Where writing goes:**

| File                               | Content                                                                   | When                      |
| ---------------------------------- | ------------------------------------------------------------------------- | ------------------------- |
| `README.md`                        | Pitch, diagram, results, demo link, reproduce steps, limitations, credits | Sketch early, finish last |
| `ATTRIBUTION.md`                   | Upstream repo URL, commit hash used, license, list of changes             | Phase 0                   |
| `services/README.md`               | Which services are built vs mirrored and why                              | Phase 4                   |
| `infra/README.md`                  | Apply order, prerequisites                                                | After Phase 3             |
| `gitops/README.md`                 | Argo layout, sync flow                                                    | After Phase 7             |
| `helm/README.md`                 | Chart structure, values reference                                         | After Phase 2             |
| `docs/decisions/NNNN-*.md`         | ADRs                                                                      | When deciding             |
| `docs/troubleshooting-log.md`      | Running log                                                               | Continuously              |
| `docs/drills/*.md`                 | Drill results                                                             | Phase 11                  |
| `docs/cost.md`, `docs/security.md` | Cost and security notes                                                   | Phases 9-12               |

---

## 6. Day 0 spike (do before committing)

Goal: confirm Robot Shop is workable. Budget: about one day.

1. Clone upstream into a scratch folder **outside** the project: `git clone https://github.com/instana/robot-shop ~/ref/robot-shop`. Record the commit hash.
2. Run it locally with `docker-compose up` per its README.
3. Check the `robotshop` Docker Hub org: images exist, last-pushed dates.
4. Try building 2-3 services from their Dockerfiles. Note which fail.
5. Note the upstream Instana agent key requirement for `web`'s nginx tracing module; we stripped that dependency in `services/web` so all 10 Robot Shop services build cleanly without commercial keys.
6. Create a `kind` cluster and confirm you can load or pull the images.

**Decision rule:** if the app is not running locally after about a day of fixing, switch to the OpenTelemetry Demo with its bundled observability left untouched. It also has PostgreSQL, Valkey and Kafka.

---

## 7. Phases

Each phase lists tasks, a done condition and the write-up due. Tags mark release milestones.

### Phase 0: Setup

- Create the repo, add the structure from section 5 (empty folders with `.gitkeep`).
- Copy only the service folders, `docker-compose.yml` and LICENSE from the scratch clone into `services/`. Delete everything else.
- Write `ATTRIBUTION.md`.
- Pre-commit hooks including gitleaks.
- AWS: separate IAM user or SSO for admin work, billing alarm via AWS Budgets, default tags plan (`Project=eks-microservices-platform`).
- Install tools: Terraform, kubectl, helm, kind, awscli, tflint, kubeconform, trivy, argocd CLI (optional).

**Done when:** repo pushed, hooks run, budget alert exists.
**Write-up:** `ATTRIBUTION.md`, `PLAN.md` committed.

### Phase 1: Understand the app

- Treat `docker-compose.yml` as the spec. For each service record: image, port, language, env vars, dependencies, health endpoint.
- Draw the dependency diagram.
- Run the app locally once more and exercise every user flow, including checkout.

Reference table (per upstream README; verify against the compose file):

| Service         | Stack              | Depends on                                    |
| --------------- | ------------------ | --------------------------------------------- |
| web             | nginx + AngularJS  | all HTTP services                             |
| catalogue       | Node.js            | MongoDB                                       |
| user            | Node.js            | MongoDB, Redis                                |
| cart            | Node.js            | Redis                                         |
| shipping        | Java               | MySQL                                         |
| ratings         | PHP                | MySQL                                         |
| payment         | Python             | RabbitMQ                                      |
| dispatch        | Go                 | RabbitMQ                                      |
| mongodb, mysql  | seeded data images | built from `services/mongo`, `services/mysql` |
| redis, rabbitmq | stock images       | none                                          |
| load-gen        | Locust             | web                                           |

Seed data (where the shop's products and users come from):

The data is hardcoded in the repo as seed scripts, not fetched from anywhere. Product catalogue and registered users live in MongoDB, and a script mongo/catalogue.js exists for the catalogue. A default login user / password exists (per Instana's article). The shipping lookup uses MySQL loaded with MaxMind data (per the upstream README).

Redis holds active shopping carts, so it is live state rather than seed data.
Read services/mongo and services/mysql (Dockerfiles and scripts) and note exactly how and when the data is loaded: at image build time, or by init scripts on the first start of an empty data directory.

This matters for Kubernetes. If data is loaded by init scripts, an empty PVC gets seeded once on first start and then persists. If data is baked into the image's data directory, mounting an empty PVC over it can hide the data and give an empty database. Test both: delete the pod (data must persist), then delete the PVC (data must reseed).

Check the size of the MySQL data before choosing PVC size and expecting first-start time.

**Probe hints** (seen in a fork's compose file, confirm in the real one): backend services answer /health on port 8080, and web answers /_health on port 80.

**Done when:** docs/architecture.md has the diagram and table with env vars, health paths and how each data store is seeded.

### Phase 2: Helm chart on kind

Learn first, template second:

1. Hand-write plain YAML for MongoDB (StatefulSet, headless Service, PVC), `catalogue` and `web`. Get them working on `kind`.
2. Add the remaining data stores and services.
3. Convert repeated Deployment/Service YAML into templates driven by a `services:` map in `values.yaml` (see section 8).
4. Install with `helm install` on kind. Exercise the whole store.
5. Diff against the upstream chart (`helm template` on the reference copy). Record differences and reasons.

**Done when:** full checkout flow works on kind from my chart.
**Write-up:** `helm/README.md`, ADR: own chart vs shipped chart, ADR: StatefulSets for MongoDB and MySQL.

### Phase 3: Terraform foundation (tag `v0.1`)

- Two roots (`infra/envs/dev/cluster/` and `infra/envs/dev/addons/`). Keep state simple (local or single pre-created S3 bucket; `infra/bootstrap/` + GitHub OIDC CI roles deferred to post-core unless automating CI).
- `modules/vpc`: 3 AZ, public and private subnets, single NAT for dev, subnet tags for load balancers.
- `modules/eks`: cluster IAM role, cluster, managed node group with its IAM role, OIDC provider, managed add-ons (VPC CNI, CoreDNS, kube-proxy, EBS CSI).
- Inline IRSA IAM roles directly in `cluster/` or `addons/` (skip a generic `modules/irsa` wrapper).
- `modules/ecr`: one repo per service, immutable tags, lifecycle policy.
- Pin Terraform and provider versions. Choose a currently supported EKS version (check AWS docs when you start).
- *Post-core polish:* compare EKS code with the community module, add `tflint` / `checkov`, and write remaining Terraform ADRs.

**Done when:** `terraform apply` gives a cluster, `kubectl get nodes` shows 3 Ready nodes, `terraform destroy` removes everything cleanly.
**Write-up (context-critical now):** `infra/README.md` (apply order + outputs). Remaining Terraform ADRs deferred to Phase 13.

### Phase 4: Images (build and push to ECR)

- All 10 Robot Shop services modernized in `services/`.
- First pass manual: build each `services/` image from its Dockerfile, tag with git SHA, push to ECR (and copy stock `redis:7-alpine` / `rabbitmq:3.12-management-alpine` into ECR).
- Automate in `images.yml` (section 10).
- Scan with Trivy. Report findings.

**Done when:** every image the chart needs is in ECR (all 10 app/DB images built from modernized Dockerfiles, plus `redis` and `rabbitmq`) and pinned by tag.
**Write-up:** `services/README.md`, ADR: 100% modernized app image build strategy.

### Phase 5: Cluster add-ons

- `gp3` StorageClass: provisioner `ebs.csi.aws.com`, `volumeBindingMode: WaitForFirstConsumer`, `allowVolumeExpansion: true`, `reclaimPolicy: Delete` (dev).
- AWS Load Balancer Controller via `helm_release` in `infra/envs/dev/addons`, with an IRSA role.
- metrics-server (needed for HPA).
- Argo CD via `helm_release` (pinned chart version) in `infra/envs/dev/addons`.

**Done when:** a test PVC binds, a test Ingress creates an ALB, `kubectl top nodes` works.
**Write-up:** ADR: ALB Ingress vs NGINX ingress.

### Phase 6: First deploy to EKS (tag `v0.2`)

- Create secrets with `scripts/create-secrets.sh` (not stored in Git).
- `helm install` my chart on EKS using `values-dev.yaml` pointing at ECR.
- Ingress via ALB
- Run the full store flow through the ALB.

**Done when:** the store works on EKS via the ALB URL.
**Write-up:** first entries in the troubleshooting log. Expect several.

### Phase 7: GitOps with Argo CD

- Root Application in `gitops/bootstrap/` (app-of-apps) applied by Terraform.
- Child Applications: `robotshop` (chart path in this repo), `metrics-server`, `kube-prometheus-stack`.
- Automated sync with `prune` and `selfHeal`.
- Uninstall the manual Helm release first, so Argo owns the app.
- Run the three experiments: scale a Deployment by hand and watch it revert, revert a tag commit, delete an object and watch it return.

**Done when:** all apps are Synced and Healthy, and a Git commit changes the cluster.
**Write-up:** `gitops/README.md`, ADRs: GitOps rationale (include "when I would not use it"), multi-source Applications vs wrapper charts.

### Phase 8: CI to GitOps handoff (tag `v0.3`)

- `images.yml` builds, scans, pushes to ECR, then commits the new image tag into `values-dev.yaml`.
- `terraform-plan.yml` and `chart-ci.yml` on pull requests.

**Done when:** a code change in `services/cart` reaches the cluster with no manual step.
**Write-up:** diagram of the CI to Git to Argo flow in `docs/architecture.md`.

### Phase 9: Scaling and availability

- Requests and limits on every container (measure with `kubectl top`, then set).
- HPA on `web`, `cart`, `catalogue` (CPU based).
- PodDisruptionBudgets for services with 2+ replicas.
- `topologySpreadConstraints` across zones.
- Readiness and liveness probes using the real health paths.
- Load test with Locust from `tests/load`.

**Done when:** a load test shows HPA scaling up and back down, with screenshots.
**Write-up:** `docs/drills/hpa-load.md`, `docs/cost.md` first version.

### Phase 10: Monitoring (light)

- kube-prometheus-stack through Argo. Small requests, short retention, Grafana via port-forward only.
- Use default dashboards.
- Verify default alert rules: crash looping, node not ready, persistent volume filling.
- Add at most 2 custom alerts (for example HPA at max replicas, pod not ready for 5 minutes).

**Done when:** I can show cluster, node and pod dashboards and trigger one alert on purpose (tag `v0.4`).

### Phase 11: Drills

See section 12. Do at least three.

### Phase 12: Security pass

- Namespace Pod Security labels (`baseline` enforce, `restricted` warn).
- `runAsNonRoot`, drop capabilities, read-only root filesystem where images allow. Document the ones that do not.
- Least-privilege IAM review of every role.
- Stretch: NetworkPolicies (default deny plus allow rules). Verify the VPC CNI network policy feature is enabled on your cluster version.
- Stretch: External Secrets Operator with AWS Secrets Manager.

**Write-up:** `docs/security.md` including known gaps (hardcoded credentials in upstream code, old base images, in-cluster single-replica databases).

### Phase 13: Remaining docs, polish, demo, publishing (tag `v1.0`)

- Wind up deferred ADRs, runbooks (`bring-up.md`, `tear-down.md`, `rollback.md`, `rotate-secret.md`), `docs/cost.md`, and community-module / linter polish (`tflint`, `checkov`, `kubeconform`).
- Finish the root `README.md`, record the demo, write the article(s), and prepare resume bullets (section 17).
- Test `make up` from a fresh clone using only the README.

---

## 8. Helm chart design

Chart name: `robotshop`. One chart, driven by values.

```
chart/
├── Chart.yaml
├── values.yaml            # defaults and structure
├── values-dev.yaml        # environment-specific: registry, tags, replicas, sizes
└── templates/
    ├── _helpers.tpl       # name/label helpers, image helper
    ├── services.yaml      # range over .Values.services: Deployment + Service
    ├── hpa.yaml           # range, only where hpa.enabled
    ├── pdb.yaml           # range, only where replicas >= 2
    ├── mongodb.yaml       # StatefulSet + headless Service + volumeClaimTemplate
    ├── mysql.yaml         # StatefulSet + headless Service + volumeClaimTemplate
    ├── redis.yaml
    ├── rabbitmq.yaml
    ├── configmap.yaml
    ├── ingress.yaml
    └── NOTES.txt
```

Skeleton of `values.yaml` (keys are my design, not upstream):

```yaml
global:
  # ECR registry host ONLY (without /robotshop, since image.repository includes robotshop/rs-*)
  registry: <account>.dkr.ecr.<region>.amazonaws.com
  imagePullPolicy: IfNotPresent
services:
  cart:
    image: { repository: robotshop/rs-cart, tag: "<set by CI>" }
    service: { type: ClusterIP, port: 8080 }
    replicas: 2
    env: { REDIS_HOST: redis, CATALOGUE_HOST: catalogue }
    probes: { path: /health, port: 8080 }
    resources:
      { requests: { cpu: 50m, memory: 64Mi }, limits: { memory: 128Mi } }
    hpa: { enabled: true, min: 2, max: 5, cpu: 70 }
data:
  mongodb: { persistence: { enabled: true, size: 5Gi, storageClass: gp3 } }
  mysql: { persistence: { enabled: true, size: 5Gi, storageClass: gp3 } }
ingress:
  enabled: true
  inboundCidrs: "<my-ip>/32"
```

**Design rules:**

- Service names must match the names the `web` nginx config and services expect (check `docker-compose.yml` and source). A wrong name gives silent 502s.
- When an HPA is enabled for a service, omit `replicas` from its Deployment, or Argo `selfHeal` will fight the HPA.
- Secrets are not in the chart or Git. Pods read them from Kubernetes Secrets created by `scripts/create-secrets.sh`. Check how each service reads credentials, since some may be hardcoded upstream. Document any that are.
- Ingress annotations: `alb.ingress.kubernetes.io/scheme: internet-facing`, `target-type: ip`, health check path, and `inbound-cidrs` limited to my IP.
- `helm lint` and `helm template | kubeconform` must pass in CI.
- MongoDB and MySQL are single replicas. State this honestly in the docs. EBS volumes are tied to one AZ, so a replacement pod must schedule in the same AZ. This is why `WaitForFirstConsumer` matters.

---

## 9. Terraform design

- **Three roots, three states:** `infra/bootstrap`, `infra/envs/dev/cluster`, `infra/envs/dev/addons`. The split avoids the problem of configuring the Kubernetes and Helm providers from a cluster that is created in the same apply.
- **Naming and tags:** `default_tags` with `Project`, `Env`, `ManagedBy=terraform`. Consistent cluster name variable.
- **Subnet tags:** `kubernetes.io/role/elb` (public), `kubernetes.io/role/internal-elb` (private), `kubernetes.io/cluster/<name>`. Missing tags break the ALB controller.
- **EKS endpoint access:** decide public, private or both for the API server and record it in an ADR. If it is public, restrict CIDRs to my IP.
- **Control plane logging:** enable only what I need. CloudWatch log groups persist after destroy and can cost money.
- **Node sizing:** pick from measured requests. Remember per-instance pod limits (ENI/IP based) on small instance types.
- **Outputs:** cluster name, kubeconfig command, ECR URLs, role ARNs.
- **Quality gates:** `terraform fmt`, `validate`, `tflint`, `checkov` (soft fail at first).
- **Version pins:** Terraform, providers, Helm chart versions, Kubernetes version.

---

## 10. CI design (GitHub Actions)

**Auth:** GitHub OIDC to AWS. No stored AWS keys. Trust policy restricted to this repo and the `main` branch (and PRs for the read-only plan role).

| Role                 | Permissions                        |
| -------------------- | ---------------------------------- |
| `gha-ecr-push`       | Push to the project ECR repos only |
| `gha-terraform-plan` | Read-only, for plan                |
| (admin, local only)  | Terraform apply                    |

**`images.yml`** (triggers: push to `main` with changes under `services/**`, and manual dispatch):

1. Build matrix over the 10 modernized `services/` images (`web`, `catalogue`, `user`, `cart`, `shipping`, `ratings`, `payment`, `dispatch`, `mongo`, `mysql`).
2. Build with `docker buildx build --platform linux/amd64`, tag with git SHA (and mirror pinned `redis:7-alpine` / `rabbitmq:3.12-management-alpine` into ECR when base/data tags change).
3. Trivy scan: gate on HIGH/CRITICAL for the images we build where base images allow it; report-only for pinned third-party data images (`redis`, `rabbitmq`). Record this policy in an ADR.
4. Push to ECR.
5. Bump job: edit the image tag in `helm/values-dev.yaml` (with `yq`) and commit as a bot with `[skip ci]`. Use a `concurrency` group so two runs do not race. If branch protection blocks the push, use a PR or a deploy key and say so in an ADR.
6. Path filters must exclude `helm/**` and `gitops/**` so the bump commit does not retrigger the build.

**`terraform-plan.yml`** (PRs touching `infra/**`): fmt check, validate, tflint, checkov, plan, upload or comment the plan.

**`chart-ci.yml`** (PRs touching `helm/**` or `gitops/**`): `helm lint`, `helm template` with `values-dev.yaml`, `kubeconform` against the target Kubernetes version.

Also: gitleaks in CI and pre-commit.

---

## 11. GitOps design

- Terraform installs Argo CD (pinned chart) and applies one root Application pointing at `gitops/bootstrap/`.
- `gitops/bootstrap/` contains one Application manifest per child: `robotshop`, `metrics-server`, `kube-prometheus-stack`.
- **Robot Shop Application:** source path `helm`, value files `values.yaml` and `values-dev.yaml`, destination namespace `robotshop` with `CreateNamespace=true`, automated `prune` and `selfHeal`.
- **Platform apps:** use multi-source Applications (upstream chart repo plus a Git ref for values in `gitops/platform/<name>/values.yaml`). Alternative is a wrapper chart per add-on. Choose one and record it in an ADR. Check your Argo CD version supports multi-source.
- Optional: sync-wave annotations so the data tier syncs before services. CRDs from kube-prometheus-stack may need `SkipDryRunOnMissingResource` or ordering.
- Argo UI via `kubectl port-forward`, not exposed publicly.
- Argo only uses Helm to render templates. `helm list` will not show releases and rollback is a Git revert.
- Private repo uses a dedicated read-only SSH Deploy Key registered as an `argocd` Secret via `scripts/create-argocd-repo-secret.sh` (never stored in Git).

---

## 12. Drills

Each drill is a file in `docs/drills/` with: hypothesis, steps, expected result, actual result, evidence (screenshot or log), lesson.

| Drill                      | Steps                                                                       | What it proves             |
| -------------------------- | --------------------------------------------------------------------------- | -------------------------- |
| Database pod kill          | Add data (cart, user), delete the MongoDB pod, check data after restart     | PVC persistence            |
| Node drain                 | `kubectl drain` one node, watch rescheduling, check PDBs and PVC AZ binding | Availability, scheduling   |
| AZ loss simulation         | Cordon and drain all nodes in one AZ                                        | Zone spread, EBS AZ limits |
| HPA under load             | Locust stepped load, watch scale up and down                                | Autoscaling                |
| Bad rollout                | Push a broken image tag, watch failure, roll back with `git revert`         | GitOps rollback            |
| Argo drift                 | Edit a live object by hand, watch Argo revert it                            | Drift correction           |
| Stretch: EKS minor upgrade | Upgrade control plane, then node group                                      | Upgrade procedure          |

Scripts live in `tests/drills/`. Keep the scripts simple.

---

## 13. Documentation templates

**ADR (`docs/decisions/NNNN-title.md`):**

```
# NNNN. Title
Status: accepted | superseded by NNNN
Date:
## Context
## Options considered
## Decision
## Consequences (including downsides)
```

**Troubleshooting log entry:**

```
### YYYY-MM-DD short title
Symptom:
Cause:
Fix:
How I found it (commands, logs):
```

**Suggested ADRs (write as you decide):**

1. Managed node groups
2. IRSA vs Pod Identity
3. ALB Ingress vs NGINX
4. StatefulSets for MongoDB and MySQL
5. Own Helm chart vs shipped chart
6. 100% modernized app image build strategy (vs upstream mirroring)
7. Multi-source Applications vs wrapper charts
8. Terraform apply local, CI plan only
9. In-cluster data stores vs RDS
10. Single NAT gateway in dev
11. Vulnerability policy for upstream images
12. EKS API endpoint access

**Root README outline:**

1. Title `# eks-microservices-platform`, subtitle "Deploying a stateful microservices application on AWS EKS with Kubernetes, Helm and Terraform", and a one-line summary that leads with Kubernetes deployment of microservices
2. Architecture diagram
3. What this demonstrates (6-8 bullets)
4. Tech stack table
5. Results (HPA numbers, drill outcomes, cost per session)
6. Demo video link
7. Reproduce it (`make up`, prerequisites, time, cost)
8. Key decisions (links to ADRs)
9. Known limitations
10. Credits (Robot Shop by Instana, Apache-2.0)

---

## 14. Cost and teardown

- Set an AWS Budgets alert before Phase 3. Tag everything.
- Billable while running: EKS control plane (about USD 0.10 per hour, verify current pricing), EC2 nodes, NAT gateway (hourly plus data), ALB, EBS volumes, CloudWatch logs.
- Run the cluster only while working. Record real costs per session in `docs/cost.md`.

**Teardown order (`make down`):**

1. Disable Argo auto-sync or delete the root Application so it does not recreate objects.
2. `scripts/pre-destroy.sh`: delete Ingress objects (releases the ALB) and PVCs (releases EBS volumes). Wait until the ALB is gone.
3. `terraform destroy` in `addons`, then `cluster`.
4. `scripts/verify-destroyed.sh`: check for leftover load balancers, target groups, EBS volumes in `available` state, ENIs, NAT gateways, Elastic IPs, security groups, CloudWatch log groups.
5. Keep `bootstrap` (state bucket, OIDC) permanently. It is cheap.

---

## 15. Known traps

- Missing subnet tags: ALB controller cannot place load balancers.
- Orphaned ALBs and EBS volumes make `terraform destroy` hang or leave charges.
- EBS volumes are AZ-bound. Use `WaitForFirstConsumer`.
- Small instance types run out of pod IPs.
- Argo `selfHeal` fights HPA if the Deployment sets `replicas`.
- Argo and Terraform managing the same object.
- Service DNS names that differ from what `web` expects.
- Env var typos between compose and Helm values.
- Resource requests set too high, leaving pods Pending.
- kube-prometheus-stack is heavy. Lower requests and retention.
- Docker Hub rate limits when pulling images into kind.
- Instana agent key needed to build the `web` image (mirror it instead).
- IRSA trust policy typos (namespace or service account name).
- Helm provider ordering when the cluster and the charts share one state (hence the split).
- Secrets accidentally committed. Use gitleaks.

---

## 16. Interview preparation

Answer each from my own docs and drills:

1. Walk me through a request from the browser to the `cart` pod and its data store.
2. How does a pod get AWS permissions?
3. What happens when a node dies? When a whole AZ goes down?
4. What happens to the database when its pod is deleted? Where does the data live?
5. Why StatefulSets for the databases? Why not RDS? What would you change in production?
6. How does a code change reach the cluster? How do you roll back?
7. Why Argo CD? When would you not use it?
8. Why Helm for this and not Kustomize or raw YAML?
9. How are secrets handled, and what is still not good enough?
10. What does this cost to run, and how do you reduce it?
11. How would you upgrade the cluster?
12. What broke, and how did you find it?
13. What did you change from the upstream chart, and why?

---

## 17. Showcase

- **GitHub repo:** public, pinned, README as per section 13, tags `v0.1` to `v1.0`, repo description as in the Names table at the top, and topics (`kubernetes`, `microservices`, `eks`, `helm`, `statefulset`, `aws`, `terraform`, `argocd`, `gitops`, `prometheus`).
- **Demo video (3-5 min):** `git push` triggers CI and Argo deploy, the store running, HPA scaling under load, pod kill with data surviving, rollback via `git revert`.
- **Articles (pick 2-3):** "Running stateful workloads on EKS: EBS, AZs and StatefulSets"; "From CI to cluster: GitHub Actions with OIDC and Argo CD"; "What broke when I deployed an archived microservices app on EKS".
- **Resume bullets (use real numbers):**
  - Deployed a multi-service microservices application with MongoDB, MySQL, Redis and RabbitMQ on AWS EKS, using hand-written Kubernetes manifests packaged as a Helm chart (StatefulSets with EBS volumes, probes, resource limits, HPA, PodDisruptionBudgets, zone spreading).
  - Validated availability and persistence with documented drills (database pod kill, node and AZ drain, HPA load test, rollback).
  - Provisioned the platform with Terraform (VPC, EKS, ECR, IRSA) and delivered it with Argo CD GitOps and GitHub Actions (OIDC) publishing images to ECR.

---

## 18. Scope control

**Execution order:** Build core Kubernetes + EKS + GitOps + Drills first; record only context-critical notes (`docs/architecture.md`, `helm/README.md`, `infra/README.md`, `docs/troubleshooting-log.md`, `docs/drills/*.md`) as you go. Wind up remaining ADRs, runbooks, articles, and demo materials in Phase 13 after the platform works.

| Tier | Items |
| --- | --- |
| **Must (Core Build)** | 2-root Terraform (`cluster/` + `addons/` for VPC/EKS/ECR + inline IRSA), EBS CSI + `gp3`, ALB Ingress, own Helm chart, persistent MongoDB + MySQL, modernized app images + `redis`/`rabbitmq` in ECR, Argo CD `robotshop` + `metrics-server`, HPA/PDB/zone spread, 3 drills + evidence, troubleshooting log |
| **Post-Core / Stretch** | `infra/bootstrap/` + GitHub OIDC CI tag-bump bot (`images.yml`), `kube-prometheus-stack` + custom alerts, `tflint`/`checkov`/`kubeconform`/pre-commit gates, community-module diff, NetworkPolicies, External Secrets, HTTPS + ExternalDNS, EKS upgrade drill, extra ADRs/runbooks/demo/articles |
| **Cut** | SLOs, Loki/Tempo, OpenTelemetry, Karpenter, service mesh, RDS for MySQL, production environment |

**If time runs short, cut in this order:** Post-Core/Stretch items, then AZ-loss drill, then extra ADRs/articles.

---

## 19. Release milestones

| Tag    | After    | Contains                                   |
| ------ | -------- | ------------------------------------------ |
| `v0.1` | Phase 3  | Terraform foundation and a working cluster |
| `v0.2` | Phase 6  | Store running on EKS from my Helm chart    |
| `v0.3` | Phase 8  | GitOps and CI to cluster pipeline          |
| `v0.4` | Phase 10 | Scaling, availability and monitoring       |
| `v1.0` | Phase 13 | Drills, security notes, docs, demo         |

---

## 20. Final checklist

- [ ] `make up` works from a fresh clone using only the README
- [ ] `make down` leaves nothing billable (`verify-destroyed.sh` is clean)
- [ ] No secrets or state files in Git history (gitleaks clean)
- [ ] LICENSE and `ATTRIBUTION.md` present, upstream credited
- [ ] 8+ ADRs, 3+ drills with evidence, populated troubleshooting log
- [ ] README has real numbers and a demo link
- [ ] `helm lint` and `kubeconform` pass, Terraform `fmt`, `validate` and `tflint` pass
- [ ] I can explain every manifest, template and Terraform resource
- [ ] I can answer every question in section 16
