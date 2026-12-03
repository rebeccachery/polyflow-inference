#!/usr/bin/env bash
# Run on each worker after 00-prereqs.sh.
# Usage: sudo JOIN_CMD="kubeadm join 10.0.0.10:6443 --token ... --discovery-token-ca-cert-hash sha256:..." bash 20-join-worker.sh
set -euo pipefail
: "${JOIN_CMD:?paste the output of 'kubeadm token create --print-join-command' from the control plane}"
eval "$JOIN_CMD"
echo ">> joined. On the control plane: kubectl get nodes -o wide"
