# 0004. Private Subnets and Single NAT Gateway for Dev

Status: accepted  
Date: 2026-12-13  

## Context
EKS worker nodes need outbound internet/AWS access to pull ECR images, reach AWS APIs, and download Helm charts, while the storefront (`web`) must be reachable over HTTP. We must decide between placing nodes in public subnets (no NAT cost) or private subnets behind a NAT Gateway.

## Options Considered
1. **Public Subnets Only (No NAT Gateway):**
   - Pros: Saves `$0.05/hr` (`~$36.50/mo`) for NAT Gateway + Elastic IP and avoids `$0.045/GB` NAT data processing fees.
   - Cons: Worker nodes receive public IPs and sit directly on the internet, deviating from real e-commerce network isolation and security practices.
2. **Private Subnets + 3 NAT Gateways (1 per AZ):**
   - Pros: Full multi-AZ high availability for outbound egress; standard production topology alongside VPC Interface Endpoints (`ECR`, `S3`, `STS`).
   - Cons: Triples fixed NAT cost (`~$99/mo`) and adds interface endpoint charges (`~$7.30/mo` per endpoint per AZ) for a single-developer dev cluster.
3. **Private Subnets across 3 AZs + Single NAT Gateway (Selected):**
   - Pros:
     - Mirrors real e-commerce security boundaries: only the internet-facing ALB sits in public subnets (`kubernetes.io/role/elb = "1"`), forwarding traffic straight to private pod IPs (`target-type: ip`) while databases, queues, and backend services remain unreachable from the internet.
     - Cuts fixed NAT Gateway cost by 67% compared to 3-AZ NAT (`~$0.05/hr`, or `~$0.15` per 3-hour dev session).
   - Cons: Single NAT Gateway in AZ 0 is a single point of failure for outbound egress if that AZ fails (acceptable in `dev`).

## Decision
Place all EKS worker nodes and pod ENIs in **private subnets** across 3 AZs, route egress through a **single NAT Gateway** in public subnet `0`, and expose only the ALB in **public subnets**.

## Consequences
- **Positive:** Realistic production VPC boundary and ALB/subnet-tag behavior at minimal session cost.
- **Trade-off:** Outbound egress depends on one AZ's NAT Gateway and incurs `$0.05/hr` + `$0.045/GB` while the cluster is up; production would expand to 1 NAT per AZ plus ECR/S3 VPC endpoints.

