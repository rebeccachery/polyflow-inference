# Runbook: translate p95 latency above SLO

**Alert:** p95 `pf_request_duration_seconds{service="translate"}` > 1.5s for 10m
**Impact:** slow translations for users; eval jobs may time out.

## 1. Triage (2 min)
```bash
kubectl -n polyflow get hpa,deploy,pods -l app.kubernetes.io/component=translate -o wide
kubectl -n polyflow top pods -l app.kubernetes.io/component=translate
```
- HPA at `maxReplicas` and CPU high → **capacity** (go to 2)
- Pods `Pending` → **scheduling** (go to 3)
- One pod much slower than others → **noisy node** (go to 4)
- Canary enabled? Compare `track` in Grafana → **bad release** (go to 5)

## 2. Capacity
- Short term: `kubectl -n polyflow patch hpa polyflow-translate -p '{"spec":{"maxReplicas":10}}'` (then make the same change in Git, or Argo CD will revert it)
- Check CPU throttling: `container_cpu_cfs_throttled_periods_total`. If high, raise the CPU limit or `INFERENCE_THREADS`.

## 3. Scheduling
`kubectl -n polyflow describe pod <pending>`: look for `Insufficient cpu/memory` or quota exceeded (`kubectl -n polyflow describe quota`).

## 4. Noisy node
`kubectl describe node <node>` for pressure conditions; `kubectl cordon <node>` and delete the slow pod.

## 5. Bad release
Set `services.translate.canary.enabled: false` in Git and sync, or `kubectl -n polyflow rollout undo deploy/polyflow-translate`.

## After
Update this runbook with what was actually true. If impact > 15 min, write a postmortem.
