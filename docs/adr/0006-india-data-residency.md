# ADR-0006: India data residency and single India region

- **Status:** Accepted
- **Date:** 2026-06-11
- **Deciders:** Engineering, Product, Compliance
- **Related:** [ADR-0004](0004-single-transactional-relational-store.md), [ADR-0007](0007-object-storage-for-raw-uploads.md)

## Context

The product launches in India and processes GST returns and associated financial/PII data (buyer names, delivery pincodes/states, GSTINs) (SEC-3). It must align with the GSTN portal, its schema cadence (REG-1, REG-2, REG-12), and Indian data-protection expectations. Operating from a single region also keeps the launch architecture simple.

## Decision

All persistent data — the transactional store (ADR-0004) and raw-file object storage (ADR-0007) — and all processing will reside in an **India region**. The system targets the GST Portal's currently supported schema versions and treats schema/version changes as an ongoing compliance obligation.

## Alternatives considered

- **Multi-region / global-first deployment.** Rejected for launch: unnecessary complexity and potential conflict with data-residency expectations for an India-only product.

## Consequences

- **Positive:** clear data-residency posture; lower latency to Indian users and GSTN; simpler compliance story.
- **Negative:** regional dependency for availability; future non-India expansion would require revisiting residency.
- **Revisit trigger:** geographic expansion beyond India, or DR requirements that mandate cross-region replication within permitted boundaries.
