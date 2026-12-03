SHELL := /bin/bash
REGISTRY ?= ghcr.io/rebeccachery
TAG ?= dev
RELEASE ?= polyflow
NS ?= polyflow
CHART := deploy/helm/polyflow-inference
SERVICES := translate asr eval

.PHONY: help
help: ## Show targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n",$$1,$$2}'

## ---------- local dev ----------
dev: ## Run stub services + postgres with docker compose
	docker compose up --build -d
	@echo "translate: http://localhost:8001/docs   asr: http://localhost:8002/docs"

dev-down: ## Stop docker compose stack
	docker compose down -v

test: ## Run unit tests for every service
	pip install -q -e libs/pfcommon
	@for s in $(SERVICES); do \
	  echo "== $$s =="; \
	  pip install -q -r services/$$s/requirements.txt -r requirements-dev.txt && \
	  (cd services/$$s && python -m pytest -q) || exit 1; \
	done

lint: ## Ruff + helm lint
	ruff check .
	helm lint $(CHART) -f $(CHART)/values-dev.yaml
	helm lint $(CHART) -f $(CHART)/values-prod.yaml

render: ## Render chart (dev values) to stdout
	helm template $(RELEASE) $(CHART) -n $(NS) -f $(CHART)/values-dev.yaml

## ---------- images ----------
build: ## Build all images (stub-only for translate/asr unless WITH_MODEL=true)
	@for s in $(SERVICES); do \
	  docker build -f services/$$s/Dockerfile --build-arg WITH_MODEL=$${WITH_MODEL:-false} \
	    -t $(REGISTRY)/polyflow-$$s:$(TAG) . || exit 1; \
	done

## ---------- kubernetes ----------
kind-up: ## Create local 3-node kind cluster
	kind create cluster --name polyflow --config infra/local/kind-config.yaml

kind-down: ## Delete kind cluster
	kind delete cluster --name polyflow

kind-load: build ## Load local images into kind
	@for s in $(SERVICES); do kind load docker-image $(REGISTRY)/polyflow-$$s:$(TAG) --name polyflow; done

addons-local: ## Install gateway, metrics-server, prometheus, cnpg into current context
	ADDONS="envoy-gateway metrics-server prometheus cnpg" bash infra/kubeadm/30-addons.sh

platform-dev: ## Apply platform guardrails (namespaces, quotas, gateway, rbac)
	kubectl apply -k deploy/platform/overlays/dev

deploy-dev: platform-dev ## Helm install/upgrade with dev values
	helm upgrade --install $(RELEASE) $(CHART) -n $(NS) -f $(CHART)/values-dev.yaml \
	  --set global.imageTag=$(TAG) --wait --timeout 10m

undeploy: ## Uninstall release
	helm uninstall $(RELEASE) -n $(NS)

## ---------- ops ----------
loadtest: ## k6 load test against BASE_URL (default: gateway port-forward on :8080)
	k6 run -e BASE_URL=$${BASE_URL:-http://localhost:8080} ops/loadtest/k6-translate.js

eval-now: ## Trigger the eval CronJob immediately
	kubectl -n $(NS) create job eval-manual-$$(date +%s) --from=cronjob/$(RELEASE)-eval

etcd-backup: ## Snapshot etcd (run on control-plane node)
	sudo bash ops/etcd-backup.sh
