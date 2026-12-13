#!/usr/bin/env bash
set -euo pipefail

# Delete Kubernetes objects that own AWS billable resources (ALBs and EBS volumes)
# before running terraform destroy.
NAMESPACE="${1:-robotshop}"

if ! kubectl get namespace "${NAMESPACE}" >/dev/null 2>&1; then
  echo "==> Namespace ${NAMESPACE} does not exist; nothing to pre-destroy."
  exit 0
fi

echo "==> Deleting Ingresses in namespace ${NAMESPACE} (releases ALBs)..."
kubectl delete ingress --all -n "${NAMESPACE}" --ignore-not-found --wait=true

echo "==> Uninstalling Helm release if present..."
if helm status robotshop -n "${NAMESPACE}" >/dev/null 2>&1; then
  helm uninstall robotshop -n "${NAMESPACE}" --wait
fi

echo "==> Deleting PVCs in namespace ${NAMESPACE} (releases EBS volumes)..."
kubectl delete pvc --all -n "${NAMESPACE}" --ignore-not-found --wait=true

echo "==> Waiting 15s for AWS ALB/EBS async detachment..."
sleep 15

echo "==> Pre-destroy Kubernetes cleanup complete."

