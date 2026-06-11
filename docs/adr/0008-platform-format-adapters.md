# ADR-0008: Per-platform format adapters

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering
- **Related:** [ADR-0003](0003-asynchronous-queue-driven-ingestion.md), [ADR-0009](0009-single-computation-path-and-versioned-exports.md)

## Context

Each marketplace exports a different layout: Amazon MTR CSVs (~85 columns, `Shipment`/`Refund`/`Cancel`), multi-sheet Meesho workbooks (TCS sales/returns + a separate invoice-details file joined by suborder number), and Flipkart workbooks (`Sales Report` + `Cash Back Report`, `Sale`/`Return`/`Cancellation`). Formats differ in column names, value formats (unrounded floats, state names vs codes), and even metadata correctness (NFR-6). The set of platforms will grow (SCL-1), and manual uploads may later be replaced by direct integrations/GSP connectors (SCL-6). A format change in one platform must not affect others (NFR-9).

## Decision

Each platform's parsing and normalisation lives in an **isolated adapter** behind a common internal interface that emits canonical normalised line items. The downstream classification/computation path (ADR-0009) is platform-agnostic. Adding a platform means adding an adapter; adding a direct integration later means replacing "upload + parse" with "connector + parse" behind the same interface.

## Alternatives considered

- **One shared parser with per-platform branching.** Rejected: branching logic entangles platforms and makes format drift risky to change.

## Consequences

- **Positive:** platforms evolve independently; new platforms and future connectors are additive; format-drift blast radius is contained to one adapter.
- **Negative:** requires and must preserve a stable canonical normalised model that all adapters target.
- **Neutral:** platform-specific quirks (e.g. Meesho invoice-number join, Flipkart Cash Back credit notes) are owned by their adapters.
