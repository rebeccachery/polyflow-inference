# Runbook: model pod not becoming Ready

```bash
kubectl -n polyflow get pods -l polyflow.dev/role=model-server
kubectl -n polyflow describe pod <pod>          # Events at the bottom tell you which case
kubectl -n polyflow logs <pod> -c <container> --previous
```

| Symptom | Likely cause | Fix |
|---|---|---|
| `Init:0/1` for minutes | `wait-for-models`: weights not on the PVC yet | `kubectl -n polyflow logs job/polyflow-model-fetch-<rev>`; check NFS mount and HF egress policy |
| `Pending` | quota, resources, or PVC not bound | `describe quota`, `describe pvc`, `get sc` |
| `CrashLoopBackOff` + `OOMKilled` | memory limit below model size | raise `resources.limits.memory` |
| `CrashLoopBackOff` + Python traceback | bad `MODEL_PATH` / `MODEL_BACKEND` | check env in `kubectl get deploy -o yaml` |
| Running, `0/1` Ready, startupProbe failing | model load slower than 5 min | raise `startupProbe.failureThreshold`; check CPU throttling |
| `ImagePullBackOff` | wrong tag / private registry | `rollout undo`; check GHCR package visibility |
