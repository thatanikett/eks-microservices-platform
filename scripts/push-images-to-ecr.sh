#!/usr/bin/env bash
set -euo pipefail

# Build all 10 modernized Robot Shop images (linux/amd64) and mirror the 2 stock
# data images (redis, rabbitmq) into private ECR.
# Usage: ./scripts/push-images-to-ecr.sh [tag]

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="${ROOT_DIR}/infra/envs/dev/cluster"
REGION="$(terraform -chdir="${TF_DIR}" output -raw aws_region)"
REGISTRY="$(terraform -chdir="${TF_DIR}" output -raw ecr_registry_url)"
TAG="${1:-sha-$(git -C "${ROOT_DIR}" rev-parse --short HEAD)}"

if [[ -z "${REGISTRY}" ]]; then
  echo "ERROR: Could not read ecr_registry_url from ${TF_DIR}" >&2
  exit 1
fi

echo "==> Logging into ECR (${REGISTRY}) in ${REGION}..."
aws ecr get-login-password --region "${REGION}" | docker login --username AWS --password-stdin "${REGISTRY}"

# Map service folder -> ECR repository name (matching helm/values.yaml)
declare -A BUILD_MAP=(
  ["mongo"]="robotshop/rs-mongodb"
  ["mysql"]="robotshop/rs-mysql-db"
  ["catalogue"]="robotshop/rs-catalogue"
  ["user"]="robotshop/rs-user"
  ["cart"]="robotshop/rs-cart"
  ["shipping"]="robotshop/rs-shipping"
  ["ratings"]="robotshop/rs-ratings"
  ["payment"]="robotshop/rs-payment"
  ["dispatch"]="robotshop/rs-dispatch"
  ["web"]="robotshop/rs-web"
)

HAS_BUILDX=false
if docker buildx version >/dev/null 2>&1; then
  HAS_BUILDX=true
elif [[ "$(uname -m)" != "x86_64" ]]; then
  echo "ERROR: docker buildx is required to build linux/amd64 images on $(uname -m)." >&2
  exit 1
fi

for svc in "${!BUILD_MAP[@]}"; do
  repo="${BUILD_MAP[$svc]}"
  target="${REGISTRY}/${repo}:${TAG}"
  echo "--> Building & pushing ${target} from services/${svc}..."
  if [[ "${HAS_BUILDX}" == "true" ]]; then
    docker buildx build --platform linux/amd64 --push -t "${target}" "${ROOT_DIR}/services/${svc}"
  else
    docker build -t "${target}" "${ROOT_DIR}/services/${svc}"
    docker push "${target}"
  fi
done

# Mirror stock data images into ECR with immutable tags matching helm/values.yaml
declare -A MIRROR_MAP=(
  ["redis:7-alpine"]="redis:7-alpine"
  ["rabbitmq:3.12-management-alpine"]="rabbitmq:3.12-management-alpine"
)

for src in "${!MIRROR_MAP[@]}"; do
  dst="${REGISTRY}/${MIRROR_MAP[$src]}"
  echo "--> Mirroring ${src} -> ${dst}..."
  docker pull --platform linux/amd64 "${src}"
  docker tag "${src}" "${dst}"
  docker push "${dst}"
done

echo "==> Done! All 12 images pushed to ${REGISTRY} (app tag: ${TAG})."
