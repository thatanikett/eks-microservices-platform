# Troubleshooting Log

Running record of incidents, root causes, and fixes encountered while building and testing the platform.

### 2026-12-13 GitHub Actions OIDC `AssumeRoleWithWebIdentity` failure (`sub` immutable ID format)

- **Symptom:** `aws-actions/configure-aws-credentials@v4` failed with `Not authorized to perform sts:AssumeRoleWithWebIdentity` even though `AWS_ROLE_ARN`, `aud=sts.amazonaws.com`, and `id-token: write` were configured.
- **Cause:** GitHub minted the OIDC `sub` claim using its newer immutable numeric ID format (`repo:thatanikett@183721066/eks-microservices-platform@1412814958:ref:refs/heads/main`), which did not match `StringEquals` on `repo:thatanikett/eks-microservices-platform:ref:refs/heads/main`.
- **Fix:** Updated `infra/envs/dev/cluster/github_oidc.tf` to use `StringLike` matching both `repo:<owner>/<repo>:ref:refs/heads/main` and `repo:<owner>@*/<repo>@*:ref:refs/heads/main`.
- **How I found it:** Decoded non-secret `iss`/`aud`/`sub` claims from `$ACTIONS_ID_TOKEN_REQUEST_URL` inside the workflow job.

### 2026-10-13 Kind startup memory overload and recurring host freeze

- **Symptom:** Laptop became unresponsive and crashed 10–15 seconds after OS boot whenever the `robotshop` Kind cluster existed.
- **Cause:**
  1. MySQL 5.7 (`rs-mysql-db`) lacked InnoDB memory caps during its initial ~16MB `10-dump.sql.gz` decompression/import, causing severe memory pressure inside the Kind node container.
  2. `docker.service` is enabled on boot and Kind node containers restart automatically, so rebooting re-launched the Kind node and all 12 pods simultaneously in a boot loop.
  3. Secondary memory/probe hazards in the initial chart: `shipping` JVM ran `-Xmx768m` inside a `512Mi` container limit, `mongodb` lacked `--wiredTigerCacheSizeGB` and spawned `mongosh` (Node.js) every 10s for both liveness and readiness, and `rabbitmq` spawned `rabbitmq-diagnostics` (Erlang VM) every 10s inside `256Mi`.
- **Fix:**
  - Stopped Docker daemon to break the boot loop; clean up old cluster with `kind delete cluster --name robotshop` before recreating.
  - Added `--innodb_buffer_pool_size=256M`, `--innodb_log_file_size=64M`, `--max_allowed_packet=64M`, and `--performance_schema=OFF` in `helm/templates/mysql.yaml` with `limits.memory: 1024Mi`.
  - Raised `shipping` `limits.memory` to `1024Mi` and `rabbitmq` `limits.memory` to `384Mi`, capped MongoDB WiredTiger cache at `0.25` GiB, switched MongoDB/RabbitMQ liveness checks to `tcpSocket`, and added `startupProbe` support for slow-booting dependencies.
- **How I found it:** Inspected container args, Dockerfiles, and Helm resource limits against host memory (`15Gi` RAM) and systemd Docker unit configuration.

### 2026-12-10 MySQL 5.7 OOMKilled in 2 seconds on Kind (`RLIMIT_NOFILE` bug)

- **Symptom:** `mysql-0` entered `OOMKilled` -> `CrashLoopBackOff` within 1–2 seconds of container start, blocking `shipping` (restarted at `2m10s` startupProbe timeout) and `ratings` (`0/1` Ready).
- **Cause:** Modern `containerd`/Kind passes a massive `RLIMIT_NOFILE` (`ulimit -n`, e.g., `1048576` or `1073741816`) into containers. MySQL 5.7 sizes internal file/table structures proportional to `nofile`, instantaneously allocating gigabytes of memory at startup before even running the SQL import and exceeding `limits.memory: 1024Mi`.
- **Fix:** Wrapped container startup in `helm/templates/mysql.yaml` with `ulimit -n 1024 && exec docker-entrypoint.sh mysqld ... --open_files_limit=1024 --table_open_cache=1024`.
- **How I found it:** Observed `mysql-0` dying with `OOMKilled` at 2s intervals in `kubectl get pods -n robotshop -w` (before SQL decompression could occur).

### 2026-12-10 Helm chart runtime & config audit before Kind re-test

- **Symptom (caught via static audit):** Checkout, ratings, and ECR image resolution would fail even after fixing memory limits.
- **Cause:**
  1. `helm/values.yaml` set `ratings` `PDO_URL` to `dbname=cities` instead of `dbname=ratings` (`services/mysql/scripts/20-ratings.sh` only grants `ratings` user access to `ratings.*`).
  2. `helm/values.yaml` set `shipping` `CART_ENDPOINT` to `http://cart:8080`, while `Controller.java` prepends `http://%s/shipping/`, yielding `http://http://cart:8080/shipping/`.
  3. `helm/values.yaml` set `payment` `PAYMENT_GATEWAY` to unresolvable `https://dummy-payment-gateway`, causing HTTP 500 on `/pay/:id`.
  4. `ratings` and `shipping` lacked `startupProbe` tolerance during MySQL's ~60s first-boot import, and `ratings` liveness used DB-dependent `/_health` instead of `/server-status`.
  5. `helm/values-dev.yaml` comment included `/robotshop` in `global.registry`, which `_helpers.tpl` would concatenate into `.../robotshop/robotshop/rs-*`.
  6. `services/user/server.js` line 95 still used deprecated/broken `res.send(500).send(e)` in `/check/:id`.
- **Fix:** Corrected all values/templates in `helm/`, fixed `services/user/server.js` line 95, and aligned `docs/architecture.md`, `services/README.md`, and `helm/README.md`.
- **How I found it:** Audited rendered Helm manifests (`helm template`) line by line against service source code (`Kernel.php`, `Controller.java`, `RetryableDataSource.java`, `payment.py`, `user/server.js`).

