# Chaos drills

Break it on purpose, fix it, and write it down. Every drill ends with a runbook update and, if it hurt, a postmortem.
Record **time to detect** and **time to recover** for each one. Those numbers go in the README.

| # | Drill | How to cause it | What should happen / what to check | CKA domain |
|---|---|---|---|---|
| 1 | **Worker node loss** | `sudo systemctl stop kubelet` on a worker (or power it off) | Node `NotReady` within ~40s; pods rescheduled after taint eviction; PDB keeps ≥1 translate serving. Check: `kubectl get nodes`, `describe node`, events | Troubleshooting |
| 2 | **Drain for maintenance** | `kubectl drain <node> --ignore-daemonsets --delete-emptydir-data` | Drain respects PDB (blocks if it would violate). Then `uncordon` | Cluster arch |
| 3 | **OOMKilled model pod** | Lower `services.translate.resources.limits.memory` to `512Mi` and sync | `CrashLoopBackOff`, `Last State: OOMKilled`. Fix limits; note the right size from Grafana | Workloads |
| 4 | **Bad image tag** | Set `global.imageTag: does-not-exist` | `ImagePullBackOff` on new ReplicaSet; old pods keep serving (`maxUnavailable: 0`). `kubectl rollout undo` | Workloads |
| 5 | **NetworkPolicy lockout** | Delete `polyflow-model-servers` policy | Gateway → 503 / timeouts. Diagnose with `kubectl exec` + `curl`, `cilium monitor --type drop` | Networking |
| 6 | **DNS outage** | `kubectl -n kube-system scale deploy coredns --replicas=0` | Eval job can't resolve services. Restore and explain why model pods kept serving | Networking |
| 7 | **PVC stuck Pending** | Set `models.pvc.storageClassName: nope` on a fresh install | PVC `Pending`, pods stuck in `Init`. `describe pvc`, check StorageClass / provisioner logs | Storage |
| 8 | **Control plane: broken static pod** | Typo in `/etc/kubernetes/manifests/kube-scheduler.yaml` | New pods stay `Pending`, no scheduler events. Read `crictl ps -a`, `journalctl -u kubelet`, fix | Troubleshooting |
| 9 | **etcd restore** | Take a snapshot, delete a namespace, restore | Namespace returns. See `ops/etcd-backup.sh` | Cluster arch |
| 10 | **Canary goes bad** | Canary with `env.MODEL_BACKEND: stub` (garbage output) at 10% | Eval against canary service fails the chrF gate → set `canary.enabled: false`, sync | Workloads |
| 11 | **kubeadm upgrade** | Upgrade control plane then workers by one minor version | Zero downtime for translate. Follow the official kubeadm upgrade doc | Cluster arch |
