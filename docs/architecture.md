# Architecture

## Request path
```mermaid
sequenceDiagram
  participant C as Client
  participant G as Envoy Gateway
  participant T as translate (stable 90% / canary 10%)
  participant P as Prometheus
  C->>G: POST /v1/translate
  G->>T: HTTPRoute weighted backendRefs
  T-->>G: {translation, model_version, track}
  G-->>C: 200
  P->>T: scrape /metrics every 15s
```

## Layers and who owns them
| Layer | Lives in | Changed by |
|---|---|---|
| Nodes, control plane, CNI | `infra/kubeadm` | cluster operator, rarely |
| Addons (gateway controller, Prometheus, CNPG, NFS, Argo CD) | `infra/kubeadm/30-addons.sh` | cluster operator |
| Platform guardrails (namespaces, PSA, quotas, default-deny, Gateway, RBAC) | `deploy/platform` (Kustomize) | cluster operator via Git |
| App (Deployments, HPA, PDB, routes, policies, eval, Postgres) | `deploy/helm` | app team via Git → Argo CD |

## Key design choices
- **CPU-first serving.** int8 CTranslate2 builds of NLLB-600M and Whisper-small run acceptably on commodity CPUs, which keeps the platform cheap enough for nonprofits and offline/edge deployments. GPU nodes can come later via `nodeSelector`/`tolerations`. See [ADR 0002](decisions/0002-cpu-first-int8.md).
- **Weights on a shared RWX volume, not in images.** Images stay around 200 MB and build in seconds; model upgrades don't need an image rebuild. A one-shot Job fetches weights; pods wait in an initContainer.
- **Eval as a first-class workload.** The same evaluator runs on a schedule (quality tracking) and against a canary Service (promotion gate). That's the product thesis of polyflow-eval, applied to its own infrastructure.
- **Canary via Gateway API weights** instead of a service-mesh dependency. It's simpler, and it's in the CKA curriculum.
- **Restricted Pod Security** + non-root, read-only root filesystem, dropped capabilities, no SA token automount.
- **Default-deny networking**, with explicit allows for gateway → model servers, Prometheus → /metrics, eval → model servers/Postgres.

## Probes
| Probe | Endpoint | Purpose |
|---|---|---|
| startup | `/readyz` | up to 5 min for model load before liveness kicks in |
| readiness | `/readyz` | out of rotation while loading / shutting down |
| liveness | `/healthz` | process wedged → restart (never checks dependencies) |

`preStop: sleep 5` gives the gateway time to drop the endpoint before SIGTERM, so rolling deploys drop no requests.
