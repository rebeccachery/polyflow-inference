# polyflow-inference

**Production-style inference and evaluation platform for Haitian Creole, running on a self-managed Kubernetes cluster.**

This is the serving and evaluation layer behind [polyflow-eval](https://github.com/rebeccachery): speech-to-text and translation models for an underrepresented language. They're deployed, scaled, observed and operated like a real production system on a kubeadm cluster I built and run myself.

> Status: 🚧 in progress. See [ROADMAP.md](ROADMAP.md). Numbers marked _TBD_ get filled in from real load tests, not estimates.

---

## The problem

Most speech and translation tooling treats languages like Haitian Creole (Kreyòl ayisyen) as an afterthought. Models exist, but nobody serves, measures or monitors them for the people who need them, such as ESL/ELL educators, literacy nonprofits and disaster-relief teams. Polyflow's bet is that **evaluation and reliable serving** are the missing infrastructure.

## What this repo does

| Component | What it is | Why it matters |
|---|---|---|
| `services/translate` | FastAPI service around NLLB-200 (distilled 600M, int8 via CTranslate2), `eng_Latn` ↔ `hat_Latn` | Small enough to serve on CPU |
| `services/asr` | FastAPI service around faster-whisper (`ht`) | Speech is how much of the community communicates |
| `services/eval` | Batch evaluator (chrF / WER) that runs as a CronJob and writes to Postgres | Turns "is the model good?" into a tracked metric, and acts as a gate for canary promotion |
| `deploy/helm` | One chart for all services: HPA, PDB, Gateway API routes, NetworkPolicies, canary traffic split | Repeatable, reviewable deploys |
| `deploy/platform` | Kustomize base and overlays for namespaces, quotas, Gateway, RBAC | Cluster guardrails, separate from app config |
| `infra/kubeadm` | Scripts to bootstrap a 3-node cluster from bare VMs | I own the control plane, so I can debug it |
| `ops/` | Load tests, chaos drills, runbooks, postmortems, etcd backup | The "operate it" part |

## Architecture

```mermaid
flowchart LR
  user[Client / polyflow-eval UI] -->|HTTPS| gw[Envoy Gateway<br/>Gateway API]
  gw -->|HTTPRoute 90%| ts[translate stable]
  gw -->|HTTPRoute 10%| tc[translate canary]
  gw --> asr[asr]
  ts & tc & asr -->|/models RO| pvc[(Model PVC<br/>NFS RWX)]
  cron[eval CronJob] --> ts
  cron --> pg[(Postgres<br/>CloudNativePG)]
  prom[Prometheus] -.scrape /metrics.-> ts & tc & asr
  prom --> graf[Grafana]
  argo[Argo CD] -.syncs.-> gw & ts & asr & cron
```

More detail: [docs/architecture.md](docs/architecture.md) · Design decisions: [docs/decisions/](docs/decisions/)

## Results

| Metric | Value |
|---|---|
| translate p95 latency @ 20 RPS (CPU, int8) | _TBD_ |
| asr real-time factor (30s clip) | _TBD_ |
| max sustained RPS before SLO breach | _TBD_ |
| chrF eng→hat on eval set | _TBD_ |
| est. cost per 1k translations | _TBD_ |
| recovery time, worker node loss | _TBD_ |

## Operating it

- **Runbooks:** [ops/runbooks](ops/runbooks)
- **Chaos drills** (the failures I deliberately cause and fix): [ops/chaos](ops/chaos)
- **Postmortems:** [ops/postmortems](ops/postmortems)
- **Load tests:** [ops/loadtest](ops/loadtest)

## Quickstart

**Local, stub models, no GPU or weights (about 2 min):**
```bash
make dev            # docker compose: translate + asr (stub backends) + postgres
curl -s localhost:8001/v1/translate -H 'content-type: application/json' \
  -d '{"text":"Good morning","source_lang":"eng_Latn","target_lang":"hat_Latn"}'
```

**Local Kubernetes (kind):**
```bash
make kind-up && make addons-local && make deploy-dev
```

**Real cluster:** follow [infra/kubeadm/README.md](infra/kubeadm/README.md).

## Stack

Python · FastAPI · CTranslate2 · faster-whisper · Kubernetes v1.35 (kubeadm) · Cilium · Envoy Gateway (Gateway API) · Helm · Kustomize · Argo CD · CloudNativePG · Prometheus / Grafana · k6 · GitHub Actions · GHCR

## What I'd do next

- GPU node pool with taints/tolerations and a vLLM-served LLM for post-editing
- KEDA autoscaling on queue depth for async batch transcription
- Expand the eval set with community-sourced Haitian Creole audio

---
Built by [Rebecca Chery](https://github.com/rebeccachery) as part of [Polyflow](https://github.com/rebeccachery). Kubernetes work maps to the CKA curriculum: [docs/cka-map.md](docs/cka-map.md).
