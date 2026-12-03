#!/usr/bin/env bash
# Install cluster addons with Helm against the current kube context.
# Pin every version: look up the current stable release of each chart and set it here.
set -euo pipefail

ADDONS="${ADDONS:-envoy-gateway metrics-server prometheus cnpg nfs argocd}"

ENVOY_GATEWAY_VERSION="${ENVOY_GATEWAY_VERSION:-}"     # e.g. v1.x.y  (oci://docker.io/envoyproxy/gateway-helm)
METRICS_SERVER_VERSION="${METRICS_SERVER_VERSION:-}"   # chart version
KPS_VERSION="${KPS_VERSION:-}"                         # kube-prometheus-stack chart version
CNPG_VERSION="${CNPG_VERSION:-}"                       # cloudnative-pg chart version
NFS_VERSION="${NFS_VERSION:-}"                         # nfs-subdir-external-provisioner chart version
ARGOCD_VERSION="${ARGOCD_VERSION:-}"                   # argo-cd chart version
NFS_SERVER="${NFS_SERVER:-}"
NFS_PATH="${NFS_PATH:-/srv/nfs/polyflow}"

ver() { [ -n "$1" ] && echo "--version $1" || { echo ">> WARNING: unpinned $2" >&2; echo ""; }; }
has() { [[ " $ADDONS " == *" $1 "* ]]; }

helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/ >/dev/null
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
helm repo add cnpg https://cloudnative-pg.github.io/charts >/dev/null
helm repo add nfs-subdir-external-provisioner https://kubernetes-sigs.github.io/nfs-subdir-external-provisioner/ >/dev/null
helm repo add argo https://argoproj.github.io/argo-helm >/dev/null
helm repo update >/dev/null

if has envoy-gateway; then
  echo ">> Envoy Gateway (installs Gateway API CRDs)"
  # shellcheck disable=SC2046
  helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm $(ver "$ENVOY_GATEWAY_VERSION" envoy-gateway) \
    -n envoy-gateway-system --create-namespace --wait
fi

if has metrics-server; then
  echo ">> metrics-server (needed by HPA and kubectl top)"
  # shellcheck disable=SC2046
  helm upgrade --install metrics-server metrics-server/metrics-server $(ver "$METRICS_SERVER_VERSION" metrics-server) \
    -n kube-system ${METRICS_INSECURE_TLS:+--set args={--kubelet-insecure-tls}} --wait
fi

if has prometheus; then
  echo ">> kube-prometheus-stack (Prometheus, Alertmanager, Grafana)"
  # shellcheck disable=SC2046
  helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack $(ver "$KPS_VERSION" kps) \
    -n monitoring --create-namespace \
    --set grafana.sidecar.dashboards.enabled=true \
    --set grafana.sidecar.dashboards.searchNamespace=ALL --wait --timeout 10m
  kubectl -n monitoring create configmap polyflow-dashboard \
    --from-file="$(dirname "$0")/../../ops/dashboards/polyflow.json" --dry-run=client -o yaml \
    | kubectl label --local -f - grafana_dashboard=1 -o yaml | kubectl apply -f -
fi

if has cnpg; then
  echo ">> CloudNativePG operator (Postgres via CRDs)"
  # shellcheck disable=SC2046
  helm upgrade --install cnpg cnpg/cloudnative-pg $(ver "$CNPG_VERSION" cnpg) -n cnpg-system --create-namespace --wait
fi

if has nfs; then
  : "${NFS_SERVER:?set NFS_SERVER for the RWX model volume}"
  echo ">> NFS provisioner -> StorageClass nfs-client (RWX)"
  # shellcheck disable=SC2046
  helm upgrade --install nfs nfs-subdir-external-provisioner/nfs-subdir-external-provisioner $(ver "$NFS_VERSION" nfs) \
    -n kube-system --set nfs.server="$NFS_SERVER" --set nfs.path="$NFS_PATH" \
    --set storageClass.name=nfs-client --set storageClass.reclaimPolicy=Retain --wait
fi

if has argocd; then
  echo ">> Argo CD"
  # shellcheck disable=SC2046
  helm upgrade --install argocd argo/argo-cd $(ver "$ARGOCD_VERSION" argocd) -n argocd --create-namespace --wait
  echo "   admin password: kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d"
fi

echo ">> addons done"
