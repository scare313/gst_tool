# Architecture Decision Records

This directory records the significant architectural decisions for the GST Tool, in [MADR](https://adr.github.io/madr/)-style format. Each record is immutable once **Accepted**; to change a decision, add a new ADR that **supersedes** the old one (and mark the old one accordingly).

Sources: [BUSINESS_UNDERSTANDING.md](../../BUSINESS_UNDERSTANDING.md) → [REQUIREMENTS.md](../../REQUIREMENTS.md) → [ARCHITECTURE.md](../../ARCHITECTURE.md).

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-modular-monolith-with-background-workers.md) | Modular monolith with background worker tier | Accepted |
| [0003](0003-asynchronous-queue-driven-ingestion.md) | Asynchronous, queue-driven file ingestion | Accepted |
| [0004](0004-single-transactional-relational-store.md) | Single transactional relational store as system of record | Accepted |
| [0005](0005-logical-multi-tenancy-with-tenant-key.md) | Logical multi-tenancy enforced by a mandatory tenant key | Accepted |
| [0006](0006-india-data-residency.md) | India data residency and single India region | Accepted |
| [0007](0007-object-storage-for-raw-uploads.md) | Object storage for raw uploaded files | Accepted |
| [0008](0008-platform-format-adapters.md) | Per-platform format adapters | Accepted |
| [0009](0009-single-computation-path-and-versioned-exports.md) | Single computation path and versioned export module | Accepted |
| [0010](0010-ai-as-advisory-isolated-consumers.md) | AI features as advisory, isolated event consumers | Accepted |

## Status values
- **Proposed** — under discussion.
- **Accepted** — decided and in force.
- **Superseded by ADR-NNNN** — replaced by a later decision.
- **Deprecated** — no longer relevant, not replaced.
