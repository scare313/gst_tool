# ADR-0004: Single transactional relational store as system of record

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering
- **Related:** [ADR-0002](0002-modular-monolith-with-background-workers.md), [ADR-0005](0005-logical-multi-tenancy-with-tenant-key.md), [ADR-0009](0009-single-computation-path-and-versioned-exports.md)

## Context

The system must produce financial returns whose totals **reconcile** across the on-screen report, the Excel export, and the JSON export (NFR-2, NFR-3, RPT-8), maintain an auditable distinction between imported and edited data (NFR-4, SEC-4), and isolate every tenant's data (SEC-2). Normalised data is naturally relational: returns, invoices/line items, per-platform datasets, document-series ranges, e-commerce-operator summaries.

## Decision

A **single managed transactional relational database** is the system of record for tenant, return, and normalised line-item data. Classification, tax computation, aggregation, and export generation all read from and write to this one transactional context. Raw uploaded files are kept separately in object storage (ADR-0007).

## Alternatives considered

- **Per-service / polyglot datastores (Option B).** Deferred: cross-store consistency complicates reconciliation and audit at launch.
- **Document/NoSQL store.** Rejected as primary store: the data is strongly relational and correctness benefits from transactions and constraints.

## Consequences

- **Positive:** transactional consistency makes totals reconcile by construction; centralised, straightforward audit trail; simplest place to enforce tenant isolation.
- **Negative:** a single store is a scaling and availability focal point; very high volume may later need partitioning or read replicas.
- **Revisit trigger:** introduce partitioning, read replicas, or per-service stores when volume (SCL-2) or the service split (ADR-0002 revisit trigger) demands it.
