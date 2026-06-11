# ADR-0010: AI features as advisory, isolated event consumers

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering, Product
- **Related:** [ADR-0003](0003-asynchronous-queue-driven-ingestion.md), [ADR-0009](0009-single-computation-path-and-versioned-exports.md)

## Context

Future AI capabilities are anticipated (anomaly detection, reconciliation assistance, natural-language queries over a return). These must not be allowed to compromise the determinism, correctness, or auditability of the tax-critical filing path (NFR-2, NFR-4, SEC-4), and they should attach without re-platforming (SCL-5, SCL-6). The system already has an event/queue backbone (ADR-0003) and a single canonical computed result (ADR-0009).

## Decision

AI features will be built as **advisory, isolated consumers** of the existing event backbone and the canonical computed return. They **read** normalised line items / computed results and **write only advisory output** (flags, suggestions, explanations) presented to the user for decision. AI components are **never** in the critical path that classifies, computes, or generates the filed return.

## Alternatives considered

- **AI inline in the computation/filing path.** Rejected: introduces non-determinism and audit ambiguity into statutory output.
- **AI with its own duplicate computation of returns.** Rejected: would drift from the single computation path (ADR-0009).

## Consequences

- **Positive:** tax-critical computation stays deterministic and auditable; AI can be added, changed, or removed without touching the filing path; clean isolation of data exposure to AI components.
- **Negative:** advisory-only AI cannot auto-correct returns; humans remain in the loop (acceptable and arguably required for statutory filings).
- **Revisit trigger:** any proposal to let AI directly modify return data must come as a new ADR superseding this one, with explicit correctness/audit controls.
