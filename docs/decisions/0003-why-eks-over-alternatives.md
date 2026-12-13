# 0003. Why Amazon EKS Over Alternatives

Status: accepted  
Date: 2026-12-13  

## Context
Robot Shop consists of 10 polyglot microservices (Node.js, Java 8, Python, PHP, Go, Nginx) backed by MongoDB, MySQL, Redis, and RabbitMQ. Deploying and operating this workload in AWS requires choosing an orchestration platform that matches both the application topology and the project's learning goals.

## Options Considered
1. **Single EC2 VM + Docker Compose:**
   - Pros: Lowest cost and simplest setup.
   - Cons: Single point of failure, no rolling updates, no multi-AZ rescheduling, and no per-service autoscaling.
2. **AWS ECS (Fargate or EC2):**
   - Pros: Zero control-plane hourly fee and tighter native AWS simplicity. For a small AWS-only team, ECS + RDS often requires less operational overhead than Kubernetes.
   - Cons: AWS lock-in, weaker multi-volume stateful database orchestration compared to Kubernetes StatefulSets, and excludes Helm, Argo CD GitOps, and portable Kubernetes manifests.
3. **Self-Managed Kubernetes (`k3s` / `kubeadm` on EC2):**
   - Pros: Avoids the `$0.10/hr` EKS control-plane charge.
   - Cons: Requires manual etcd backups, certificate rotation, CNI/CSI plumbing, and lacks AWS-native IRSA and managed node group ergonomics.
4. **Amazon EKS with Managed Node Groups (Selected):**
   - Pros:
     - Standardized deployment model across all 6 runtimes via our existing Helm chart (nearly identical manifests across local Kind and AWS).
     - Full Kubernetes workload depth: StatefulSets with AZ-bound EBS PVCs, probes, HPA, PodDisruptionBudgets, IRSA, ALB IP-target Ingress, and Argo CD GitOps.
   - Cons: Control plane costs `$0.10/hr` (`~$73/mo` if left running) and requires strict session teardown discipline.

## Decision
Deploy the platform on **Amazon EKS** (Kubernetes `1.36` under Standard Support) with managed `x86_64` node groups, tearing down the cluster between work sessions.

## Consequences
- **Positive:** Portable Kubernetes workload engineering skills, direct parity with local Kind testing, and full support for stateful drills and GitOps.
- **Trade-off:** Higher hourly cost and operational complexity than ECS or Docker Compose; mitigated via `terraform destroy` after sessions and AWS Budgets alerts.

