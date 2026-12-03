# ADR 0001: Self-managed kubeadm cluster instead of EKS/GKE

**Status:** accepted · **Date:** 2026-11

## Context
I need a cluster for a production-style inference platform, and I'm preparing for the CKA. Managed control planes hide etcd, static pods, certificates and upgrades.

## Decision
Run a 3-node kubeadm cluster on commodity VMs. Keep everything above the node layer (Helm chart, Kustomize platform, Argo CD) portable, so it would run unchanged on a managed service.

## Consequences
- ➕ Full visibility into the control plane; real practice for etcd restore, upgrades and certificate rotation
- ➕ Low, predictable cost
- ➖ I own control-plane availability (single control plane = not HA). Acceptable for this stage; documented as a known limitation
- ➖ No cloud load balancer. Gateway is exposed via NodePort/hostNetwork or MetalLB
- Migration path: swap `infra/kubeadm` for Terraform + a managed service; `deploy/` stays the same
