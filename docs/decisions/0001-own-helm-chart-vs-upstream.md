# 0001. Own Helm Chart vs Upstream Reference Chart

Status: accepted  
Date: 2026-10-13  

## Context
The upstream Robot Shop project provided sample Kubernetes manifests and an archived Helm chart. However, deploying modern microservices to AWS EKS requires granular control over container specifications, resource allocations, health probes, stateful persistence, and GitOps integration.

## Options Considered
1. **Use Upstream Shipped Helm Chart:**
   - Pros: Immediate out-of-the-box manifests.
   - Cons: Outdated Kubernetes API versions, hardcoded image registries, lacked unified parameterization, unoptimized resource requests, and lacked explicit volume mount handling for modernized container runtimes.
2. **Kustomize Overlays:**
   - Pros: Native `kubectl` support, no templating language.
   - Cons: High YAML verbosity across 11 microservices without the ability to dynamically parameterize repetitive deployment patterns across environments (Kind vs EKS).
3. **Hand-Written Single Helm Chart Driven by Values (Selected):**
   - Pros:
     - Implements a DRY workload pattern (`templates/services.yaml`) generating 8 stateless microservices from a single values dictionary.
     - Clear environment separation: `values.yaml` for local Kind testing (preloaded images, NodePort exposure) vs `values-dev.yaml` for AWS EKS (ECR tags, ALB Ingress, gp3 storage classes).
     - Full line-by-line defensibility and transparency.

## Decision
Build and maintain our own custom Helm chart under `helm/` with dedicated templates for StatefulSets (`mongodb`, `mysql`), stateless services (`services.yaml`), caching/queues (`redis`, `rabbitmq`), and ingress (`ingress.yaml`).

## Consequences
- **Positive:** Full understanding and control of all Kubernetes manifests; seamless parameterization for CI/CD and Argo CD GitOps pipelines; eliminates legacy upstream technical debt.
- **Trade-off:** Requires authoring and maintaining chart templates and values schemas internally.
