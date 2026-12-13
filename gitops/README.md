# GitOps (Argo CD)

Pull-based continuous delivery using Argo CD's **App of Apps** pattern.

## Ownership Boundary

- **Terraform (`infra/envs/dev/cluster` + `addons`)** owns AWS infrastructure (`VPC`, `EKS`, `ECR`, `IRSA`) and cluster bootstrap add-ons (`gp3` StorageClass, `aws-load-balancer-controller`, `metrics-server`, `argocd`).
- **Argo CD (`gitops/`)** owns the `robotshop` application workload (`helm/` + `values.yaml` + `values-dev.yaml`). No Kubernetes object is managed by both Terraform and Argo CD.

## Layout

```text
gitops/
├── README.md
├── bootstrap/
│   └── root-app.yaml      # Watches gitops/apps/
└── apps/
    └── robotshop.yaml     # Renders helm/ with values.yaml + values-dev.yaml
```

## Private Repository Authentication (One-Time Setup)

Argo CD authenticates to the private repository using a dedicated, **read-only SSH Deploy Key** (never tied to a personal user account, never committed to Git):

1. Generate the key once on your workstation:
   ```bash
   ssh-keygen -t ed25519 -N "" -f ~/.ssh/argocd_eks_microservices_ed25519 -C "argocd-read-only"
   ```
2. Add `~/.ssh/argocd_eks_microservices_ed25519.pub` under GitHub Repo -> **Settings -> Deploy keys -> Add deploy key** with **Allow write access** unchecked.

## Handing Off Ownership From Manual Helm to Argo CD

1. Uninstall the manual Helm release first (PVCs created by StatefulSets are retained by Kubernetes so database data persists):
   ```bash
   helm uninstall robotshop -n robotshop --wait
   ```
2. Register the deploy-key Secret in `argocd` and apply the root Application:
   ```bash
   make gitops-up
   ```
3. Watch Argo CD sync `robotshop`:
   ```bash
   kubectl get applications -n argocd -w
   kubectl get pods -n robotshop -w
   ```

## Accessing Argo CD UI (Port-Forward Only)

```bash
# Initial admin password
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo

# Port-forward UI to http://localhost:8081 (username: admin)
kubectl port-forward svc/argocd-server -n argocd 8081:80
```

## Self-Heal & GitOps Drift Tests

1. **Manual scale drift:** `kubectl scale deploy/cart -n robotshop --replicas=4` -> watch Argo CD revert it back to `2` (`selfHeal: true`).
2. **Deleted resource recovery:** `kubectl delete svc/catalogue -n robotshop` -> watch Argo CD recreate it automatically.
3. **Git-driven rollout + rollback:** change a replica count or tag in `helm/values-dev.yaml`, `git push`, confirm cluster updates, then run `git revert HEAD && git push` and watch Argo CD roll back.

