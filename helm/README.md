# Robot Shop Helm Chart

Hand-written, production-ready Helm chart for deploying the polyglot Robot Shop microservices platform on Kubernetes (local Kind testing and AWS EKS).

---

## 1. Architectural Highlights

- **DRY Stateless Workloads (`templates/services.yaml`):**
  Rather than repeating duplicate Deployment and Service manifests for 8 stateless microservices (`catalogue`, `user`, `cart`, `shipping`, `ratings`, `payment`, `dispatch`, `web`), a single parameterized template iterates over `.Values.services`.
- **Stateful Data Tier (`templates/mongodb.yaml`, `templates/mysql.yaml`):**
  - **MongoDB:** Deployed as a single-replica `StatefulSet` with persistent volume mount at `/data/db` and `--wiredTigerCacheSizeGB 0.25`. Seed data (`catalogue.js`, `users.js`) executes automatically on first boot when `/data/db` is empty.
  - **MySQL:** Deployed as a single-replica `StatefulSet` with persistent volume mount strictly at `/data` (customized in `my.cnf` from upstream `/var/lib/mysql`). Configured with InnoDB/memory caps (`--innodb_buffer_pool_size=256M`, `--innodb_log_file_size=64M`, `--max_allowed_packet=64M`, `--performance_schema=OFF`) and a tolerant `startupProbe` allowing up to 160 seconds to decompress and load the ~16MB SQL dump.
- **In-Memory Cache & Message Queue (`templates/redis.yaml`, `templates/rabbitmq.yaml`):**
  - **Redis 7.0:** ClusterIP service backing active shopping cart sessions.
  - **RabbitMQ 3.12:** Dual-port service exposing AMQP (`5672`) for transaction processing and management UI (`15672`).
- **Probe & Dependency Resilience:**
  - `shipping` and `ratings` use `startupProbe` tolerance during MySQL's first-boot import, and `ratings` separates Apache liveness (`/server-status`) from DB readiness (`/_health`) to prevent crash loops.
- **Environment Flexibility:**
  - **Kind (Local):** Driven by `values.yaml`, using local preloaded container images (`robotshop/*:2.1.0`), standard storage classes, and NodePort exposure for `web` on `30080 -> 8080`.
  - **AWS EKS:** Driven by `values-dev.yaml`, referencing private Amazon ECR registries, AWS EBS CSI `gp3` storage class (`WaitForFirstConsumer`), and AWS ALB Ingress Controller.

---

## 2. Directory Structure

```text
helm/
├── Chart.yaml              # Chart metadata (v0.1.0, appVersion 2.1.0)
├── README.md               # Chart design and values documentation
├── values.yaml             # Default configuration (Kind local testing)
├── values-dev.yaml         # AWS EKS dev environment overrides
└── templates/
    ├── _helpers.tpl        # Standard labels, fullname, and image resolvers
    ├── services.yaml       # Range template for all stateless services
    ├── mongodb.yaml        # MongoDB StatefulSet + Service + PVC
    ├── mysql.yaml          # MySQL StatefulSet + Service + PVC
    ├── redis.yaml          # Redis Deployment + Service
    ├── rabbitmq.yaml       # RabbitMQ Deployment + Service
    └── ingress.yaml        # Optional Ingress (AWS ALB)
```

---

## 3. Configuration Reference (`values.yaml`)

| Parameter | Description | Default (Local / Kind) | EKS Dev Override |
| :--- | :--- | :--- | :--- |
| `global.registry` | Prefix registry URL (host only, without `/robotshop`) | `""` (local images) | `<account>.dkr.ecr.<region>.amazonaws.com` |
| `global.imagePullPolicy` | Kubernetes image pull policy | `IfNotPresent` | `IfNotPresent` |
| `services.<name>.image.repository` | Container image repository | `robotshop/rs-<name>` | `robotshop/rs-<name>` |
| `services.<name>.image.tag` | Container image tag | `2.1.0` | Git SHA (bumped by CI) |
| `services.<name>.replicas` | Number of pod replicas | `1` | `2` (`1` for `dispatch`) |
| `services.<name>.service.type` | Service type (`ClusterIP` / `NodePort`) | `ClusterIP` (`web` uses `NodePort`) | `ClusterIP` |
| `data.mongodb.persistence.storageClass` | StorageClass for MongoDB PVC | `""` (default hostpath) | `gp3` |
| `data.mysql.persistence.storageClass` | StorageClass for MySQL PVC | `""` (default hostpath) | `gp3` |
| `ingress.enabled` | Enable Kubernetes Ingress resource | `false` | `true` |
| `ingress.className` | Ingress class | `alb` | `alb` |

---

## 4. Local Deployment on Kind

### Prerequisites
1. Create the Kind cluster and **immediately disable auto-restart + cap node memory** so a host reboot never relaunches the cluster in a loop:
   ```bash
   kind create cluster --config kind-config.yaml
   docker update --restart=no --memory=6g --memory-swap=6g robotshop-control-plane
   ```
2. Build local images and preload them into Kind:
   ```bash
   docker compose build
   ./scripts/load-images-to-kind.sh
   ```

### Install Chart
```bash
helm install robotshop ./helm --namespace robotshop --create-namespace
```

### Verify Pods & Services
```bash
kubectl get pods -n robotshop -w
```
Wait for all pods to transition to `Running` and `Ready (1/1)`.

### Access Application
Access via browser at [http://localhost:8080](http://localhost:8080) (mapped via NodePort 30080).

### Local Kind Safety Notes
- `kind` creates node containers with `--restart=on-failure:1` by default. Always run `docker update --restart=no --memory=6g --memory-swap=6g robotshop-control-plane` right after cluster creation so:
  - A crash or unclean shutdown never auto-restarts the cluster on next OS boot.
  - Docker OOM-kills inside the `6g` cgroup instead of freezing the host OS.
- Delete the Kind cluster when done testing (`kind delete cluster --name robotshop`), or disable Docker auto-start (`sudo systemctl disable docker.service docker.socket`) while testing locally.
- Keep `shipping` `limits.memory` at `1024Mi` (matches `-Xmx768m` in `services/shipping/Dockerfile`) and leave the MySQL InnoDB args intact to avoid first-boot memory spikes.
