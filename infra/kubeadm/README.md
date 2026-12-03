# Bootstrapping the cluster with kubeadm

**Target:** 1 control plane + 2 workers, Ubuntu 24.04, 2 vCPU / 4–8 GB each (workers: 4 vCPU / 8 GB if you run real models). Any cheap VPS provider or a homelab works.

> Doing this by hand at least once is the best CKA prep there is. Run each script **step by step**, read what it does, and break things in between.

| Step | Where | Script |
|---|---|---|
| 1. OS prep, containerd, kubeadm/kubelet/kubectl | **all nodes** | `sudo bash 00-prereqs.sh` |
| 2. `kubeadm init` + CNI (Cilium) | control plane | `sudo bash 10-init-control-plane.sh` |
| 3. Join workers | each worker | paste the `kubeadm join ...` printed by step 2 (or `20-join-worker.sh`) |
| 4. Addons (Gateway, metrics, Prometheus, CNPG, NFS storage, Argo CD) | laptop with kubeconfig | `bash 30-addons.sh` |
| 5. Platform + app | laptop | `kubectl apply -k deploy/platform/overlays/prod` → `kubectl apply -f deploy/argocd/apps.yaml` |

## Versions
`K8S_MINOR=1.35` matches the current CKA exam environment. Addon chart versions are pinned as variables at the top of `30-addons.sh`. **Look up the current stable release of each and pin it**, never `latest`.

## NFS for the model volume
On the control plane (or a separate box): `sudo apt install nfs-kernel-server`, export `/srv/nfs/polyflow`, and install `nfs-common` on every worker. Then set `NFS_SERVER` / `NFS_PATH` for `30-addons.sh`.

## Firewall ports
Control plane: 6443, 2379-2380, 10250, 10257, 10259 · Workers: 10250, 30000-32767 · Cilium: 4240, 8472/udp.
