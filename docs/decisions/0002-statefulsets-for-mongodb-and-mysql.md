# 0002. StatefulSets for MongoDB and MySQL Data Tier

Status: accepted  
Date: 2026-10-13  

## Context
Robot Shop depends on stateful relational and document datastores:
- **MongoDB:** Stores product catalogue items and registered user accounts.
- **MySQL:** Stores geographical distance mapping and shipping cities loaded from a 16MB SQL dump.

In Kubernetes, managing persistent database workloads requires predictable network identity, deterministic storage lifecycle, and safe pod rescheduling.

## Options Considered
1. **Managed Cloud Databases (AWS RDS MySQL + DocumentDB):**
   - Pros: Automated Multi-AZ failover, automated snapshots, point-in-time recovery, and zero EBS-AZ lock-in.
   - Cons: DocumentDB has no `t3.micro` tier (minimum `db.t3.medium`, `~$0.078/hr` per instance = `~$113/mo` for 2 instances) and RDS + DocumentDB would roughly double dev session cost while slowing down `terraform apply`/`destroy` cycles. It also abstracts away Kubernetes storage mechanics (`StorageClass`, EBS CSI IRSA, `WaitForFirstConsumer` AZ-binding) that this project explicitly exercises.
2. **Multi-Replica Replicated Databases via Kubernetes Operators (e.g., Percona / MongoDB Operator):**
   - Pros: Provides database-level high availability across AZs inside Kubernetes (replica elections, automatic failover, backups).
   - Cons: Simply setting `replicas: 3` on a raw `StatefulSet` does not replicate data—it creates 3 split-brain independent databases. Real HA requires configuring MongoDB ReplicaSets (oplogs + connection string updates in `catalogue`/`user`) and MySQL Group Replication / InnoDB Cluster + ProxySQL/Router, adding heavy operator/RAM overhead beyond dev requirements.
3. **Standard Kubernetes Deployments with PVCs:**
   - Pros: Simple manifest definition.
   - Cons: Deployments do not guarantee stable network identity and use rolling replacement that causes `Multi-Attach` errors on `ReadWriteOnce` block storage (AWS EBS).
4. **Single-Replica StatefulSets with VolumeClaimTemplates (Selected for Dev):**
   - Pros:
     - Guarantees stable network identity (`mongodb-0`, `mysql-0`) and ordered startup/termination.
     - `volumeClaimTemplates` binds dedicated `gp3` PVCs strictly to pod `0`, preserving data across pod restarts and node replacements.
     - `WaitForFirstConsumer` binds each EBS volume in the same Availability Zone where the pod first schedules.
   - Cons (Explicit Availability Gap):
     - **Durability != Availability:** Data on the EBS PVC survives crashes, **but a single replica is a single point of failure for reads and writes**. During a pod restart (~15–60s), node drain (1–3 min), or AZ outage (indefinite because EBS volumes cannot cross AZs), checkout/catalogue/shipping/ratings fail until the pod returns in that same AZ.

## Critical Technical Details
- **MongoDB Mount Path:** Mounted at `/data/db`. Official initialization scripts in `/docker-entrypoint-initdb.d/` only trigger if `/data/db` is completely empty.
- **MySQL Mount Path:** The modernized `rs-mysql-db` container configures `datadir = /data` in `my.cnf`. Therefore, the PVC volume mount is mapped strictly to `/data` rather than the default `/var/lib/mysql`.
- **MySQL Startup Tolerance:** Initial bootstrap decompresses and executes the 16MB SQL dump (~60s). `mysql.yaml` caps `RLIMIT_NOFILE` (`ulimit -n 1024`), InnoDB/table caches, and `performance_schema=OFF`, and uses a 160-second `startupProbe` window.

## Decision
Deploy MongoDB and MySQL as single-replica `StatefulSet` resources backed by `volumeClaimTemplates` in `dev`.

## Consequences
- **Positive:** Zero extra managed-DB cost in `dev`, deterministic PVC persistence across restarts, and direct testing of EBS CSI / AZ constraints.
- **Production Gap (What Changes in Prod):** Never run single-replica StatefulSet databases in production. Replace them with **Multi-AZ RDS MySQL + DocumentDB** (preferred) or a **3-node operator-managed replicated cluster across 3 AZs** with automated backups.
