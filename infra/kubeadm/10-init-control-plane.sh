#!/usr/bin/env bash
# Run on the control-plane node after 00-prereqs.sh.
set -euo pipefail
cd "$(dirname "$0")"

export CONTROL_PLANE_IP="${CONTROL_PLANE_IP:-$(hostname -I | awk '{print $1}')}"
export K8S_VERSION="${K8S_VERSION:-v1.35.0}"   # match the kubeadm you installed: kubeadm version -o short
CILIUM_VERSION="${CILIUM_VERSION:?set CILIUM_VERSION to the current stable Cilium release}"

echo ">> kubeadm init (advertise ${CONTROL_PLANE_IP}, ${K8S_VERSION})"
envsubst <kubeadm-config.yaml >/tmp/kubeadm-config.yaml
kubeadm init --config /tmp/kubeadm-config.yaml --upload-certs

echo ">> kubeconfig for the invoking user"
USER_HOME=$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)
mkdir -p "$USER_HOME/.kube"
cp /etc/kubernetes/admin.conf "$USER_HOME/.kube/config"
chown "$(id -u "${SUDO_USER:-root}")":"$(id -g "${SUDO_USER:-root}")" "$USER_HOME/.kube/config"
export KUBECONFIG=/etc/kubernetes/admin.conf

echo ">> Cilium CNI (also enforces NetworkPolicy)"
if ! command -v cilium >/dev/null; then
  CLI_VER=$(curl -fsSL https://raw.githubusercontent.com/cilium/cilium-cli/main/stable.txt)
  curl -fsSL "https://github.com/cilium/cilium-cli/releases/download/${CLI_VER}/cilium-linux-amd64.tar.gz" \
    | tar xz -C /usr/local/bin
fi
cilium install --version "${CILIUM_VERSION}" --set ipam.operator.clusterPoolIPv4PodCIDRList=10.244.0.0/16
cilium status --wait

echo ">> worker join command:"
kubeadm token create --print-join-command | tee /root/join-command.sh
echo ">> after workers join, approve kubelet serving certs:"
echo "   kubectl get csr | awk '/kubelet-serving.*Pending/{print \$1}' | xargs -r kubectl certificate approve"
