# CKA curriculum → where it shows up in this repo

Confirm the current domain list and weights on the official Linux Foundation CKA page before your exam.

| CKA domain | What I did here | Where |
|---|---|---|
| **Cluster Architecture, Installation & Configuration** | kubeadm bootstrap, containerd/systemd cgroups, etcd backup & restore, kubeadm upgrade, RBAC + CSR-based users, Helm, Kustomize, CRD-based operators (CNPG, Prometheus Operator) | `infra/kubeadm`, `ops/etcd-backup.sh`, `deploy/platform/base/rbac.yaml`, chaos #9, #11 |
| **Workloads & Scheduling** | Deployments, rolling update strategy, rollback, HPA, resource requests/limits, LimitRange/ResourceQuota, topology spread, nodeSelector/tolerations, Jobs/CronJobs, init containers, probes | `deploy/helm/.../templates/deployments.yaml`, `hpa-pdb.yaml`, `eval-cronjob.yaml`, chaos #3, #4, #10 |
| **Services & Networking** | ClusterIP Services, Gateway API (GatewayClass, Gateway, HTTPRoute, weighted traffic split), NetworkPolicies (default-deny + allows), CoreDNS, Cilium CNI | `templates/services.yaml`, `httproute.yaml`, `networkpolicy.yaml`, `deploy/platform/base/gateway.yaml`, chaos #5, #6 |
| **Storage** | StorageClass (NFS, RWX), dynamic provisioning, PVC access modes, reclaim policy, read-only mounts, CNPG-managed PVCs | `templates/models.yaml`, `30-addons.sh` (nfs), chaos #7 |
| **Troubleshooting** | Node failure, broken static pods, kubelet logs, OOMKilled, ImagePullBackOff, Pending PVCs, NetworkPolicy drops, metrics via Prometheus | `ops/chaos`, `ops/runbooks`, `ops/postmortems` |

## Exam-day muscle memory to drill on this cluster
```bash
alias k=kubectl; export do="--dry-run=client -o yaml"
k create deploy x --image=nginx $do > x.yaml
k expose deploy x --port 80 $do
k create role r --verb=get,list --resource=pods -n polyflow
k auth can-i list pods -n polyflow --as rebecca --as-group polyflow:oncall
k get events -A --sort-by=.lastTimestamp | tail
journalctl -u kubelet --since "10 min ago" | tail -50
crictl ps -a
```
