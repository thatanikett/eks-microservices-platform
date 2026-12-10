# Attribution

This repository uses Stan's Robot Shop as the sample microservices workload for Kubernetes, Helm, Terraform, and GitOps platform engineering.

- **Upstream repository:** [instana/robot-shop](https://github.com/instana/robot-shop) (archived)
- **Upstream commit hash:** `<record-commit-hash-used>`
- **License:** [Apache License 2.0](./LICENSE)

## Summary of Changes from Upstream

- Removed upstream orchestrator manifests (`helm/`, `K8s/`, `DCOS/`, etc.) and replaced them with a custom Helm chart under [`helm/`](./helm/).
- Modernized base images and toolchains across `services/` (`node:18-alpine`, `maven:3.9-eclipse-temurin-8` / `eclipse-temurin:8-jre-alpine`, `python:3.11-slim`, `php:8.2-apache`, `golang:alpine`, `nginx:1.27-alpine`).
- Decoupled `services/web` from mandatory commercial Instana agent build keys and added SPA history fallback routing (`try_files`).
- Fixed Express HTTP 500 error-handler syntax in `services/user/server.js`.

