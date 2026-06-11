# ADR-0005: Logical multi-tenancy enforced by a mandatory tenant key

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering, Security
- **Related:** [ADR-0004](0004-single-transactional-relational-store.md)

## Context

The product is multi-tenant: a seller may have one GSTIN, and an accountant may manage many seller GSTINs (SCL-3). Tenant data isolation is the **highest-severity risk** — one client's GST/financial/PII data must never appear in another's session (SEC-1, SEC-2, SEC-3). At the same time, launch speed and operability favour a single store (ADR-0004).

## Decision

Adopt **logical (row-level) multi-tenancy** in the shared relational store, keyed by a mandatory tenant identifier (scoped to GSTIN). Tenant scoping is **enforced centrally**, not left to individual queries, so that no data path can omit the tenant key. A tenant boundary wraps every request and every background job.

Physical isolation (schema-per-tenant or database-per-tenant) is **not** adopted at launch but is a supported later escalation for high-sensitivity or enterprise clients.

## Alternatives considered

- **Database-per-tenant / schema-per-tenant from day one.** Rejected for launch: strongest isolation but heavy operational cost (migrations, provisioning, monitoring × tenants) that does not pay off at early scale.
- **Per-query tenant filtering with no central enforcement.** Rejected: a single missed filter is a data-leak; isolation must not depend on per-call discipline.

## Consequences

- **Positive:** simplest path to launch with provable isolation when enforcement is centralised; easy cross-tenant operational tooling.
- **Negative:** a central-enforcement defect has broad blast radius; noisy-neighbour effects share one store.
- **Revisit trigger:** escalate specific tenants to schema- or database-per-tenant when contractual/sensitivity requirements or scale demand stronger physical isolation — a contained change under ADR-0004.
