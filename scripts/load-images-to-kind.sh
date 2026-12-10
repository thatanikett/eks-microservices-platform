#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${1:-robotshop}"

IMAGES=(
  "robotshop/rs-mongodb:2.1.0"
  "robotshop/rs-mysql-db:2.1.0"
  "redis:7-alpine"
  "rabbitmq:3.12-management-alpine"
  "robotshop/rs-catalogue:2.1.0"
  "robotshop/rs-user:2.1.0"
  "robotshop/rs-cart:2.1.0"
  "robotshop/rs-shipping:2.1.0"
  "robotshop/rs-ratings:2.1.0"
  "robotshop/rs-payment:2.1.0"
  "robotshop/rs-dispatch:2.1.0"
  "robotshop/rs-web:2.1.0"
)

echo "==> Loading images into Kind cluster: ${CLUSTER_NAME}"

for img in "${IMAGES[@]}"; do
  echo "--> Loading ${img}..."
  kind load docker-image "${img}" --name "${CLUSTER_NAME}"
done

echo "==> All images successfully loaded into Kind cluster!"
