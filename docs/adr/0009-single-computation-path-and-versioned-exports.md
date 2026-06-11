# ADR-0009: Single computation path and versioned export module

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering
- **Related:** [ADR-0004](0004-single-transactional-relational-store.md), [ADR-0008](0008-platform-format-adapters.md)

## Context

On-screen figures, the Excel export, and the JSON export must agree for the same return (RPT-8), under a single documented rounding/truncation policy (NFR-3) and reconciling totals (NFR-2). The GSTR-1 JSON/Excel formats track GSTN schema versions (sample observed: GST3.1.6) and will change over time (REG-2, REG-12). Tax-critical logic — B2B/B2C classification, POS derivation, intra/inter split, B2CS aggregation, netting of returns — must be deterministic and auditable.

## Decision

There is **one computation path**: classification, tax split, aggregation, and the canonical computed return are produced once and shared by every consumer. The on-screen report and both export formats are **renderers** over that single computed result — they do not re-derive tax figures. The export logic sits behind a **versioned export module** so a GSTN schema change is localised to a new export version without touching computation.

## Alternatives considered

- **Per-output computation (report, Excel, JSON each compute their own figures).** Rejected: guarantees drift between views and breaks reconciliation.
- **Embedding schema version assumptions throughout the code.** Rejected: makes schema upgrades invasive and error-prone.

## Consequences

- **Positive:** totals reconcile by construction; rounding policy applied in one place; schema upgrades are contained and testable; tax logic is deterministic and auditable.
- **Negative:** the canonical computed-return model must be rich enough to feed all renderers, including future ones.
- **Neutral:** AI consumers (ADR-0010) read the same canonical result rather than recomputing.
