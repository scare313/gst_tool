# ADR-0002: Modular monolith with a background worker tier

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering, Product
- **Related:** [ADR-0003](0003-asynchronous-queue-driven-ingestion.md), [ADR-0004](0004-single-transactional-relational-store.md)

## Context

The product is a multi-tenant SaaS launching in India that prepares GSTR-1 returns. The workload is **bimodal** — quiet for most of the month, then a sharp spike at filing deadlines — and the **heavy work is ingestion** (large, format-fragile Excel/CSV uploads), not serving interactive reads. Tax correctness must reconcile across views and exports (NFR-2, RPT-8), and time-to-market for a compliant first release matters (REG-1, REG-2).

[ARCHITECTURE.md](../../ARCHITECTURE.md) evaluated three options: (A) modular monolith + background workers, (B) service-oriented, (C) serverless pipeline.

## Decision

We will build a **modular monolith**: one deployable application with clean internal module boundaries (ingestion · classification/computation · export · reconciliation · tenancy/auth · platform-format adapters), fronted by a stateless web tier and supported by a separately scalable **background worker tier** for heavy ingestion and computation. The web and worker tiers autoscale independently.

The two heaviest seams — **ingestion** and **computation** — are kept clean enough to be extracted into standalone services later (Option B) without a rewrite.

## Alternatives considered

- **Option B — service-oriented.** Rejected for launch: its benefits (independent scaling, clean AI/integration seams) are largely *future* benefits paid for with *present* operational complexity, cross-service consistency cost, and higher fixed cost.
- **Option C — serverless pipeline.** Rejected: function time/memory limits make very large uploads fragile (would require chunking), and distributed state makes tax correctness and tenant isolation harder to prove; deepest vendor lock-in.

## Consequences

- **Positive:** fastest compliant path to launch; lowest operational complexity; correctness and reconciliation are simplest in one transactional context; bursty peaks absorbed by scaling tiers.
- **Negative:** a single deployable can become a bottleneck for large independent teams; discipline is required to keep module boundaries from eroding.
- **Revisit trigger:** split ingestion and/or computation into services (Option B) when ingestion volume or peak concurrency outgrows independent worker scaling, or when separate teams own those areas.
