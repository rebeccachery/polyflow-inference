#!/usr/bin/env bash
# Run on EVERY node (control plane + workers). Ubuntu 22.04/24.04.
set -euo pipefail
K8S_MINOR="${K8S_MINOR:-1.35}"

echo ">> disable swap (kubelet requires it off by default)"
swapoff -a
sed -i '/ swap / s/^/#/' /etc/fstab

echo ">> kernel modules + sysctls for container networking"
cat >/etc/modules-load.d/k8s.conf <<EOF
overlay
br_netfilter
EOF
modprobe overlay
modprobe br_netfilter
cat >/etc/sysctl.d/99-kubernetes.conf <<EOF
net.bridge.bridge-nf-call-iptables  = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward                 = 1
EOF
sysctl --system >/dev/null

echo ">> containerd with systemd cgroup driver"
apt-get update -y
apt-get install -y containerd apt-transport-https ca-certificates curl gpg nfs-common gettext-base
mkdir -p /etc/containerd
containerd config default >/etc/containerd/config.toml
sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
systemctl restart containerd
systemctl enable containerd

echo ">> kubeadm / kubelet / kubectl v${K8S_MINOR} from pkgs.k8s.io"
mkdir -p /etc/apt/keyrings
curl -fsSL "https://pkgs.k8s.io/core:/stable:/v${K8S_MINOR}/deb/Release.key" \
  | gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v${K8S_MINOR}/deb/ /" \
  >/etc/apt/sources.list.d/kubernetes.list
apt-get update -y
apt-get install -y kubelet kubeadm kubectl
apt-mark hold kubelet kubeadm kubectl   # upgrades are a deliberate drill, not an accident
systemctl enable kubelet

echo ">> done. Next: 10-init-control-plane.sh (control plane) or kubeadm join (workers)"
