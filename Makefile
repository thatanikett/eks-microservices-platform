.PHONY: lint cluster-init cluster-plan cluster-up addons-init addons-up push-images gitops-up down verify-destroyed

CLUSTER_DIR := infra/envs/dev/cluster
ADDONS_DIR  := infra/envs/dev/addons

lint:
	helm lint ./helm
	helm lint ./helm -f ./helm/values.yaml -f ./helm/values-dev.yaml
	terraform fmt -check -recursive infra

cluster-init:
	terraform -chdir=$(CLUSTER_DIR) init

cluster-plan: cluster-init
	terraform -chdir=$(CLUSTER_DIR) plan

cluster-up: cluster-init
	terraform -chdir=$(CLUSTER_DIR) apply

addons-init:
	terraform -chdir=$(ADDONS_DIR) init

addons-up: addons-init
	terraform -chdir=$(ADDONS_DIR) apply

push-images:
	./scripts/push-images-to-ecr.sh

gitops-up:
	./scripts/create-argocd-repo-secret.sh
	kubectl apply -f gitops/bootstrap/root-app.yaml

down:
	./scripts/pre-destroy.sh
	terraform -chdir=$(ADDONS_DIR) destroy -auto-approve || true
	terraform -chdir=$(CLUSTER_DIR) destroy

verify-destroyed:
	./scripts/verify-destroyed.sh

