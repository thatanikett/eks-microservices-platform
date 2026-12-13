#!/usr/bin/env bash
set -euo pipefail

# Audit AWS account after terraform destroy for any leftover billable resources.
REGION="${1:-us-east-1}"
CLUSTER_NAME="${2:-robotshop-dev}"
ISSUES=0

echo "==> Checking AWS region=${REGION} for leftover resources (${CLUSTER_NAME})..."

ALBS=$(aws elbv2 describe-load-balancers --region "${REGION}" \
  --query "LoadBalancers[?contains(LoadBalancerName, 'k8s-') || contains(LoadBalancerName, 'robotshop')].LoadBalancerName" --output text)
if [[ -n "${ALBS}" ]]; then
  echo "WARNING: Leftover Load Balancers: ${ALBS}"
  ISSUES=$((ISSUES + 1))
fi

EBS_AVAIL=$(aws ec2 describe-volumes --region "${REGION}" \
  --filters Name=status,Values=available \
  --query "Volumes[].VolumeId" --output text)
if [[ -n "${EBS_AVAIL}" ]]; then
  echo "WARNING: Available (unattached) EBS volumes: ${EBS_AVAIL}"
  ISSUES=$((ISSUES + 1))
fi

NATS=$(aws ec2 describe-nat-gateways --region "${REGION}" \
  --filter Name=state,Values=available,pending \
  --query "NatGateways[].NatGatewayId" --output text)
if [[ -n "${NATS}" ]]; then
  echo "WARNING: Active NAT Gateways: ${NATS}"
  ISSUES=$((ISSUES + 1))
fi

EIPS=$(aws ec2 describe-addresses --region "${REGION}" \
  --query "Addresses[?AssociationId==null].PublicIp" --output text)
if [[ -n "${EIPS}" ]]; then
  echo "WARNING: Unassociated Elastic IPs (billed hourly): ${EIPS}"
  ISSUES=$((ISSUES + 1))
fi

LOGS=$(aws logs describe-log-groups --region "${REGION}" \
  --log-group-name-prefix "/aws/eks/${CLUSTER_NAME}" \
  --query "logGroups[].logGroupName" --output text)
if [[ -n "${LOGS}" ]]; then
  echo "WARNING: Leftover EKS CloudWatch Log Groups: ${LOGS}"
  ISSUES=$((ISSUES + 1))
fi

if [[ "${ISSUES}" -eq 0 ]]; then
  echo "==> CLEAN: Zero leftover billable resources detected."
else
  echo "==> FOUND ${ISSUES} resource category(s) still present. Clean them up before leaving."
  exit 1
fi

