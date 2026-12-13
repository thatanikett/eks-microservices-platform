#!/usr/bin/env bash
set -euo pipefail

# Register the private GitHub repository in Argo CD using a read-only SSH deploy key.
# Usage: ./scripts/create-argocd-repo-secret.sh [path-to-private-key]

KEY_PATH="${1:-${ARGOCD_SSH_KEY_PATH:-${HOME}/.ssh/argocd_eks_microservices_ed25519}}"
REPO_URL="git@github.com:thatanikett/eks-microservices-platform.git"
SECRET_NAME="repo-eks-microservices-platform"
NAMESPACE="argocd"

if [[ ! -f "${KEY_PATH}" ]]; then
  echo "ERROR: SSH private key not found at ${KEY_PATH}" >&2
  echo "Generate a dedicated read-only deploy key once with:" >&2
  echo "  ssh-keygen -t ed25519 -N \"\" -f \"${KEY_PATH}\" -C \"argocd-read-only\"" >&2
  echo "Then add ${KEY_PATH}.pub under GitHub Repo -> Settings -> Deploy keys (leave 'Allow write access' UNCHECKED)." >&2
  exit 1
fi

echo "==> Registering private repo credential Secret (${SECRET_NAME}) in namespace ${NAMESPACE}..."
kubectl create secret generic "${SECRET_NAME}" \
  --namespace "${NAMESPACE}" \
  --from-literal=type=git \
  --from-literal=url="${REPO_URL}" \
  --from-file=sshPrivateKey="${KEY_PATH}" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl label secret "${SECRET_NAME}" \
  --namespace "${NAMESPACE}" \
  argocd.argoproj.io/secret-type=repository \
  --overwrite

echo "==> Private repository secret configured for ${REPO_URL}."

