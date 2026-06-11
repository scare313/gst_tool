# ADR-0007: Object storage for raw uploaded files

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering
- **Related:** [ADR-0003](0003-asynchronous-queue-driven-ingestion.md), [ADR-0004](0004-single-transactional-relational-store.md), [ADR-0006](0006-india-data-residency.md)

## Context

Uploads are large binary/text files (multi-sheet workbooks, large CSVs). They must be retained for traceability and re-processing, kept separate from normalised relational data, and held under retention/disposal controls once a period is closed (SEC-5, SEC-7). The transactional store (ADR-0004) is the wrong place for large blobs.

## Decision

Raw uploaded files are stored **as-is in object storage** in the India region (ADR-0006), referenced from the transactional store. Background workers (ADR-0003) read the raw file from object storage to parse it; the raw file remains the source for re-processing and audit.

## Alternatives considered

- **Storing file blobs in the relational database.** Rejected: bloats the transactional store, hurts performance and backups.
- **Discarding files after parsing.** Rejected: loses the ability to re-process, audit, or diagnose schema-drift issues.

## Consequences

- **Positive:** keeps the transactional store lean; durable, cheap retention; clean separation of raw vs normalised data; supports re-processing and audit.
- **Negative:** two stores to keep consistent (object reference + records) and to govern under retention policy.
- **Neutral:** retention/disposal rules (SEC-7) apply primarily here.
