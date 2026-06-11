# Architecture — GST Tool

> Derived from [REQUIREMENTS.md](REQUIREMENTS.md) and [BUSINESS_UNDERSTANDING.md](BUSINESS_UNDERSTANDING.md).
> This document presents candidate architectures, their trade-offs, and a recommendation. It contains **no code** — only structural and technology-selection reasoning.

## Driving context

The shape of the system is set by seven business constraints, each tied to requirements:

| Constraint | What it forces | Key requirements |
|---|---|---|
| **Launch in India** | Data residency in India; rupee/locale handling; alignment with GSTN portal and its schema cadence | REG-1, REG-2, REG-12, SEC-3 |
| **SaaS product** | Hosted, always-on, self-service onboarding, billing, versioned releases | NFR-1, NFR-7 |
| **Multi-tenant** | Strict per-GSTIN / per-client data isolation; one accountant managing many sellers | SCL-3, SEC-1, SEC-2 |
| **GST (financial) data** | Confidentiality, integrity, audit trail, retention; correctness that reconciles | SEC-1, SEC-4, SEC-5, SEC-7, NFR-2, NFR-4 |
| **Large Excel uploads** | Parse multi-sheet/CSV files with broken metadata; long-running, memory-heavy work off the request path | FR-5, FR-6, NFR-6, NFR-8, SCL-2 |
| **Future AI features** | Room for an inference path (anomaly detection, reconciliation assist, NL queries) without re-platforming | (forward-looking; SCL-5/6) |
| **Future integrations** | Direct platform/GSP connectors instead of manual upload later | SCL-1, SCL-6, REG-12 |

Two cross-cutting realities dominate the design:
1. **Workload is bursty and bimodal** — quiet most of the month, then a sharp spike around filing deadlines (monthly ~11th for GSTR-1, quarterly cycles). Capacity must flex.
2. **Ingestion is the hard part, not serving** — uploads are large, format-fragile, CPU/memory-bound, and must not block the interactive UI. Most of the architecture question is really "where does parsing/computation run."

---

## 1. Architecture Options

Three coherent options, from simplest to most distributed. All assume an India region, a browser SPA front end, an object store for raw uploads, and a relational store for tenant/return data — they differ in **how compute is structured**.

### Option A — Modular monolith + background workers
A single deployable application (cleanly separated internal modules: ingestion, classification, GSTR-1 builder, export, reconciliation, tenancy/auth) backed by one managed relational database. Large uploads are handed to a **background worker pool** (queue-driven) so parsing/computation runs off the web request. Object storage holds raw files; the database holds normalised line items and generated returns. Multi-tenancy by a tenant/GSTIN key with row-level isolation.

- **Shape:** one codebase, one DB, N stateless web instances + M workers, autoscaled.
- **AI/integrations later:** added as new modules or as separate workers calling out; the queue already exists to absorb them.

### Option B — Service-oriented (a few right-sized services)
Split along the natural seams that already appear in the requirements: an **Ingestion/Parsing service** (the heavy, independently scalable part), a **Computation/GSTR-1 service** (classification, tax split, aggregation, export generation), a **Tenant/Identity/Billing service**, and a thin **API/BFF** for the SPA. Services communicate over a queue/event bus for ingestion and synchronous APIs for interactive reads. Each service owns its data or shares a partitioned store.

- **Shape:** 3–4 services, independent deploy/scale, a message bus, separate datastores or schemas.
- **AI/integrations later:** natural homes — an AI service and connector services subscribe to the same events.

### Option C — Serverless / function-per-step pipeline
Ingestion as an event-driven pipeline: upload to object store → event triggers parse function → emits normalised records → triggers classify/compute functions → assembles return. Interactive APIs as functions behind a gateway. Managed serverless datastore or managed relational. Scale-to-zero between filing peaks.

- **Shape:** many small functions, managed event wiring, pay-per-use, near-zero idle cost.
- **AI/integrations later:** add functions/subscribers; fits the event model well.

---

## 2. Trade-offs

| Dimension | A — Modular monolith + workers | B — Service-oriented | C — Serverless pipeline |
|---|---|---|---|
| **Time-to-launch** | **Fastest** — one codebase, one deploy | Slower — service boundaries, contracts, infra | Medium — little infra, but pipeline wiring + cold-start tuning |
| **Large-upload handling (NFR-8, SCL-2)** | Good — dedicated workers scale independently of web | **Best** — ingestion scales in isolation | Risky — function time/memory limits hurt very large files; needs chunking |
| **Bursty filing-peak scaling (SCL-2/4)** | Good — scale web + worker tiers | Good — scale the hot service only | **Best on cost** — scale-to-zero off-peak |
| **Multi-tenant isolation (SEC-2, SCL-3)** | Good with disciplined row-level isolation; isolation is a code concern | **Strong** — can isolate per service/store; clearer blast-radius control | Good, but isolation logic spread across many functions = larger surface to audit |
| **Correctness/consistency (NFR-2, NFR-4)** | **Easiest** — single DB, transactional, one place for tax logic | Harder — cross-service consistency, eventual state | Hardest — distributed state, many failure points to reconcile |
| **Operational complexity** | **Lowest** — one thing to run, debug, trace | High — distributed tracing, versioned contracts, more to monitor | Medium-high — many functions, cold starts, harder local repro |
| **Cost at low/early volume** | Low fixed cost | Highest fixed cost (idle services) | **Lowest** — pay per use |
| **Audit trail & data integrity (SEC-4/5)** | Centralised, straightforward | Needs cross-service event log | Needs careful event sourcing |
| **AI features later** | Add module/worker; fine | **Clean fit** — dedicated service | Clean fit — added functions |
| **Future integrations/GSP connectors** | Add modules; fine for a few | **Clean fit** — connector services | Clean fit — connector functions |
| **Vendor lock-in** | Low–medium | Medium | **High** — deepest managed-service coupling |
| **Team size that fits** | Small team | Larger / multiple teams | Small team, serverless-fluent |

**Reading the table:** the decisive tensions are (1) ingestion is heavy and must not be capped by function limits, which counts against C; (2) tax correctness and tenant isolation are far simpler with one transactional store, which favours A; (3) B's benefits (independent scaling, clean AI/integration seams) are real but mostly **future** benefits paid for with **present** complexity and cost.

---

## 3. Recommended Architecture

**Recommendation: Option A — a modular monolith with a queue-driven background worker tier — for launch, structured so the ingestion and computation modules can be peeled off into Option B services later without rewrite.**

### Why this fits the constraints
- **Launch in India / time-to-market** — one codebase in a single India region is the fastest path to a correct, compliant first release, and keeps all GST data resident in-country (REG-1, SEC-3).
- **Large Excel uploads** — moving parsing/computation to **background workers** behind a queue satisfies NFR-8/SCL-2 without the function size/time limits that make Option C fragile for big files. Raw files go to object storage; the web tier stays responsive (NFR-1, NFR-7).
- **Bursty filing peaks** — the web and worker tiers autoscale independently, so the monthly/quarterly spike is absorbed by adding workers, not by re-architecting.
- **Multi-tenant GST data** — a single transactional database with a mandatory tenant/GSTIN key gives the **simplest provable isolation and the easiest reconciliation and audit trail** (SEC-2, SEC-4, NFR-2, NFR-4) — exactly where financial correctness must not be compromised. Per-tenant separation can be tightened (schema-per-tenant for larger clients) as scale demands without changing the application model.
- **Correctness** — keeping classification, the intra/inter tax split, aggregation, and export generation in one transactional context is the lowest-risk way to make on-screen totals, Excel, and JSON agree (NFR-2, RPT-8).

### How it stays open to the future
- **Clean internal module boundaries** (ingestion · classification/computation · export · reconciliation · tenancy/auth · platform-format adapters) mean the two heaviest seams — **Ingestion** and **Computation** — are the obvious first extractions into standalone services (Option B) if and when volume or team size demands it. The queue between web and workers is already the integration point.
- **Platform formats as pluggable adapters** — each marketplace's layout is an isolated adapter (NFR-9), so adding platforms (SCL-1) or, later, **direct GSP/marketplace integrations** (SCL-6) replaces "upload + parse" with "connector + parse" behind the same internal interface.
- **AI features** attach to the same event/queue backbone — a future anomaly-detection or reconciliation-assist capability consumes normalised line-item events and writes advisory results, with no change to the core filing path. Keeping AI strictly **advisory and isolated** also keeps tax-critical computation deterministic and auditable.
- **Schema-version agility** — the JSON/Excel export sits behind a versioned export module so GSTN schema changes (REG-2, REG-12) are localised.

### What this explicitly defers (and the trigger to revisit)
- **Splitting into services (Option B)** — revisit when ingestion volume or peak concurrency outgrows independent worker scaling, or when separate teams own ingestion vs computation.
- **Serverless ingestion (Option C)** — only attractive if idle-cost pressure dominates and files can be reliably chunked under function limits; not worth the distributed-correctness cost at launch.
- **Per-tenant physical isolation** — start with logical (row-level) isolation; escalate to schema- or database-per-tenant for enterprise/high-sensitivity clients as a later, contained change.

### Risks to manage regardless of option
- **Tenant data leakage** is the highest-severity risk — every data path must carry the tenant key; this should be enforced centrally, not per query.
- **Rounding/total drift** between views and exports (NFR-3) must be settled by one shared computation path, which the monolith makes natural.
- **GSTN schema drift** (REG-12) and **platform format drift** (SCL-6) are ongoing operational risks; the adapter + versioned-export boundaries above are the containment strategy.
