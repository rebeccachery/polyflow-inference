# ADR 0002: CPU-first, int8-quantized serving

**Status:** accepted · **Date:** 2026-11

## Context
Polyflow's users (literacy nonprofits, ESL/ELL programs, relief teams) have small budgets and sometimes poor connectivity. GPU hours are expensive, and many target deployments are offline or edge devices.

## Decision
Serve NLLB-200 distilled 600M and Whisper-small as int8 CTranslate2 models on CPU. Treat GPU as an optional node pool, not a requirement.

## Consequences
- ➕ Runs on cheap VMs today and points toward offline devices later
- ➕ Forces honest latency/throughput measurement (see README results)
- ➖ Higher latency than GPU; larger models are out of reach on CPU
- Revisit when: a measured p95 SLO can't be met at acceptable cost, or an LLM post-editing step is added
