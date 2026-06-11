# ADR-0003: Asynchronous, queue-driven file ingestion

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering
- **Related:** [ADR-0002](0002-modular-monolith-with-background-workers.md), [ADR-0007](0007-object-storage-for-raw-uploads.md), [ADR-0010](0010-ai-as-advisory-isolated-consumers.md)

## Context

Platform uploads (Amazon MTR CSVs, multi-sheet Meesho/Flipkart workbooks, the GST Portal report) are large, CPU/memory-bound, and format-fragile — including broken sheet-dimension metadata (NFR-6). Parsing them on the web request path would block the interactive UI and risk timeouts, violating responsiveness (NFR-1) and large-upload performance (NFR-8, SCL-2). A failed upload must not discard previously imported valid data (NFR-7).

## Decision

File processing will be **asynchronous and queue-driven**. The web tier accepts an upload, stores the raw file, enqueues a processing job, and returns immediately; background workers (ADR-0002) parse, classify, compute, and persist normalised records, updating job status the UI can poll. The same queue/event backbone is the integration point for future services and AI consumers.

## Alternatives considered

- **Synchronous parsing in the request.** Rejected: blocks the UI, risks timeouts on large files, couples upload UX to compute cost.
- **Serverless function pipeline.** Considered in ADR-0002; rejected primarily due to function size/time limits on large files.

## Consequences

- **Positive:** responsive UI; ingestion scales independently; retries and partial-failure handling are natural; a ready integration seam for services/AI.
- **Negative:** introduces asynchronous status/feedback (jobs, progress, eventual results) that the UX must handle; requires idempotent, retry-safe job design.
- **Neutral:** per-upload confirmation summaries (RPT-5) are produced when a job completes, not instantly on submit.
