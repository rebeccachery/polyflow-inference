# Roadmap

Paced alongside CKA prep (about 10 weeks). Tick boxes as you go. Each milestone ends with something you can post.

## Weeks 1–2: Cluster and first service
- [ ] `make dev` works locally with stub backends
- [ ] Provision 3 VMs; run `infra/kubeadm` scripts; `kubectl get nodes` shows 3 Ready
- [ ] Cilium installed; `cilium status` green
- [ ] etcd snapshot taken and **restored** once (`ops/etcd-backup.sh`)
- [ ] translate (stub) deployed with Helm to `polyflow` namespace
- 📣 Post: "Building a Haitian Creole inference platform on a cluster I bootstrapped myself"

## Weeks 3–4: Packaging, storage, CI/CD
- [ ] NFS provisioner + RWX StorageClass; model-fetch Job populates PVC
- [ ] translate and asr running **real** models from the PVC
- [ ] CloudNativePG cluster up; eval CronJob writes results
- [ ] GitHub Actions: tests, helm lint, kubeconform, images to GHCR
- [ ] Argo CD syncing `values-dev.yaml`
- 📣 Update GitHub profile README and pin this repo

## Weeks 5–6: Networking, security, observability
- [ ] Envoy Gateway + HTTPRoutes; TLS on the prod listener
- [ ] Default-deny NetworkPolicies verified (try to curl around them)
- [ ] RBAC: create an `oncall` user via CSR and bind `polyflow-deployer`
- [ ] HPA scaling verified under load; PDB respected during `kubectl drain`
- [ ] Grafana dashboard: p50/p95 latency, RPS, error rate, replicas
- 📣 Blog post 1: architecture and trade-offs

## Weeks 7–8: Operate it
- [ ] k6 load test; fill in the Results table in README
- [ ] Canary: ship translate v2 at 10% weight, gate on eval chrF, promote or roll back
- [ ] Run all drills in `ops/chaos/README.md`; write runbooks as you fix them
- [ ] At least 2 postmortems written
- 📣 Blog post 2: "I broke my cluster on purpose, 6 ways"

## Weeks 9–10: Polish and exam
- [ ] Architecture diagram exported as PNG for LinkedIn
- [ ] 3-minute demo video (problem → deploy → load → break → recover)
- [ ] killer.sh sessions done; book and pass CKA
- 📣 Launch post: case study + CKA badge
