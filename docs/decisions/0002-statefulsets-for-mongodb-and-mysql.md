# 0002. StatefulSets for MongoDB and MySQL Data Tier

Status: accepted  
Date: 2026-10-13  

## Context
Robot Shop depends on stateful relational and document datastores:
- **MongoDB:** Stores product catalogue items and registered user accounts.
- **MySQL:** Stores geographical distance mapping and shipping cities loaded from a 16MB SQL dump.

In Kubernetes, managing persistent database workloads requires predictable network identity, deterministic storage lifecycle, and safe pod rescheduling.

## Options Considered
1. **Managed Cloud Databases (AWS RDS / DocumentDB):**
   - Pros: High availability, automated backups, out-of-band management.
   - Cons: High cost for dev/learning platform, violates the core goal of mastering stateful Kubernetes workloads (PVCs, StorageClasses, EBS CSI AZ constraints).
2. **Standard Kubernetes Deployments with PVCs:**
   - Pros: Simple manifest definition.
   - Cons: Deployments do not guarantee stable network identity. Scaling or recreating a Deployment pod can result in multi-attach volume errors, especially when backed by single-attach block storage (AWS EBS / HostPath).
3. **Single-Replica StatefulSets with VolumeClaimTemplates (Selected):**
   - Pros:
     - Guarantees stable network identity and ordered startup/termination.
     - `volumeClaimTemplates` dynamically provisions dedicated PVCs tied strictly to pod index `0` (`mongodb-data-mongodb-0`, `mysql-data-mysql-0`).
     - Volume persists across pod restarts and deletions, preventing data loss.
     - Prepares for AWS EKS deployment with `gp3` StorageClass (`WaitForFirstConsumer`), ensuring pods and EBS volumes bind in the same Availability Zone.

## Critical Technical Details
- **MongoDB Mount Path:** Mounted at `/data/db`. Official initialization scripts in `/docker-entrypoint-initdb.d/` only trigger if `/data/db` is completely empty.
- **MySQL Mount Path:** The modernized `rs-mysql-db` container configures `datadir = /data` in `my.cnf`. Therefore, the PVC volume mount is mapped strictly to `/data` rather than the default `/var/lib/mysql`.
- **MySQL Startup Tolerance:** Initial bootstrap decompresses and executes the 16MB SQL dump, requiring up to 60 seconds. A Kubernetes `startupProbe` was implemented with a 150-second tolerance window to prevent prematurely failing readiness probes.

## Decision
Deploy both MongoDB and MySQL as single-replica `StatefulSet` resources backed by `volumeClaimTemplates`.
