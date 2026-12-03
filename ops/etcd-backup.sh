#!/usr/bin/env bash
# Snapshot etcd on a kubeadm control plane. Restore steps below. Practice both: it's on the CKA.
set -euo pipefail
OUT="${OUT:-/var/backups/etcd/etcd-$(date +%Y%m%d-%H%M%S).snapshot.db}"
mkdir -p "$(dirname "$OUT")"

ETCDCTL_API=3 etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save "$OUT"

etcdutl snapshot status "$OUT" -w table
echo "saved $OUT"

# ---- RESTORE (manual, deliberate) ----
# 1. etcdutl snapshot restore <file> --data-dir /var/lib/etcd-restore
# 2. edit /etc/kubernetes/manifests/etcd.yaml: hostPath for etcd-data -> /var/lib/etcd-restore
# 3. kubelet recreates the static pod; wait, then: kubectl get pods -A
