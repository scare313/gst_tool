# ADR-0001: Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering, Product

## Context

The GST Tool is moving from analysis ([BUSINESS_UNDERSTANDING.md](../../BUSINESS_UNDERSTANDING.md), [REQUIREMENTS.md](../../REQUIREMENTS.md)) into design ([ARCHITECTURE.md](../../ARCHITECTURE.md)). The architecture document recommends a specific approach and explicitly defers several others. Those choices, and the conditions under which they should be revisited, need a durable, reviewable home so that future contributors understand *why* the system is shaped as it is and do not silently undo decisions.

## Decision

We will capture significant architectural decisions as Architecture Decision Records (ADRs) in `docs/adr/`, in MADR-style format, numbered sequentially. ADRs are immutable once Accepted; a decision is changed only by a new ADR that supersedes the prior one.

## Consequences

- **Positive:** decisions, their rationale, and their trade-offs are traceable; revisit-triggers are recorded rather than remembered; onboarding is faster.
- **Negative:** a lightweight ongoing discipline is required to author and review ADRs.
- **Neutral:** ADRs describe decisions, not implementation; they complement (do not replace) the architecture document.
