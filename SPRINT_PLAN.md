# Sprint Plan — GST SaaS

> Derived from [REQUIREMENTS.md](REQUIREMENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [docs/adr/](docs/adr/), and [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).
> Planning only — no code. Sprints are 2 weeks each. Priorities (M/S/C) and requirement IDs reference REQUIREMENTS.md.
> Sequencing principle: prove the **highest-risk, highest-value spine first** — ingest → classify → generate → export for one platform — then widen coverage, then harden for SaaS scale and compliance.

## Release milestones
- **Internal alpha** — end of Sprint 3 (one-platform end-to-end GSTR-1 for a single tenant).
- **Private beta** — end of Sprint 5 (all three platforms, manage-data, both exports, real users on invite).
- **GA launch (India)** — end of Sprint 7 (multi-tenant, reconciliation, accessibility, security hardening).
- **Post-GA** — Sprint 8+ (quarterly filing, integrations, AI advisory).

---

## Sprint 0 — Foundations & de-risking
**Goals**
- Establish the engineering baseline and resolve the open questions that block correct computation.
- Lock the canonical data model and the GSTN schema target before building on them.

**Deliverables**
- Repo, environments (India region per [ADR-0006](docs/adr/0006-india-data-residency.md)), CI/CD skeleton, secrets management, observability baseline.
- Tenancy/auth approach documented and scaffolded (logical tenant key, [ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md)).
- **Canonical normalised line-item model** and **canonical computed-return model** specified ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)).
- Decisions logged for BUSINESS_UNDERSTANDING §7 blockers needed early: rounding policy (NFR-3), state-name→POS code map, "Success Record" counting rule, GSTR-1 JSON schema version target (REG-2).
- A curated set of the real sample files as fixtures + their expected outputs (golden masters).

**Acceptance criteria**
- A developer can run the empty app in all environments via CI.
- The rounding policy and POS mapping are written down and reviewed by a GST domain reviewer.
- Golden-master input/output fixtures (from `input_data/` and `output_data/`) are committed and documented.
- Schema-version target confirmed (sample observed: GST3.1.6).

**Risks**
- GST domain ambiguity unresolved → blocks all computation. *Mitigation:* secure a tax SME for sign-off this sprint.
- Over-engineering tenancy before product shape is proven. *Mitigation:* scaffold only; full enforcement in Sprint 6.

---

## Sprint 1 — Ingestion spine (one platform)
**Goals**
- Prove the async upload→parse pipeline end-to-end for the most complex single platform (Amazon MTR).

**Deliverables**
- Upload → object storage → queue → worker parse pipeline ([ADR-0003](docs/adr/0003-asynchronous-queue-driven-ingestion.md), [ADR-0007](docs/adr/0007-object-storage-for-raw-uploads.md)).
- **Amazon adapter** (MTR B2B + B2C CSVs) producing canonical line items ([ADR-0008](docs/adr/0008-platform-format-adapters.md)): handles Shipment/Refund/Cancel, buyer GSTIN, HSN, ship-to state, tax columns (FR-5/6/8).
- Per-upload confirmation summary (success records + taxable sale) (FR-7, RPT-5).
- Job status surfaced to a minimal UI; error card on parse failure (FR-10).

**Acceptance criteria**
- Uploading the sample Amazon B2C file yields the documented summary (23 records, ₹6,056.15) and B2B (2 records, ₹569.52), matching golden masters.
- Cancellations are excluded; refunds captured as credit notes with negative values (FR-15/16).
- A malformed file fails the job without losing prior data (NFR-7) and shows an actionable error.

**Risks**
- ~85-column CSV with broken/edge formatting. *Mitigation:* adapter is fixture-driven against real files.
- Async UX complexity (progress/eventual results). *Mitigation:* simple polling first; refine later.

---

## Sprint 2 — Classification & GSTR-1 computation (one platform)
**Goals**
- Turn canonical line items into a correct, reconciling GSTR-1 for the Amazon data.

**Deliverables**
- Single computation path ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)): B2B/B2C split (FR-11), POS derivation + state normalisation (FR-12/14), intra/inter tax split (FR-13, REG-3), B2CS aggregation by POS+rate (FR-17), tax computation (FR-18).
- Sections 4A, 7, 12, 13 generated for the Amazon dataset (FR-25/26).
- On-screen GSTR-1 section view (summary-first, expandable) per DESIGN_SYSTEM (RPT-1).

**Acceptance criteria**
- Computed 4A/7/12/13 figures match the golden-master output for the Amazon subset.
- Intra-state rows produce CGST+SGST split equally; inter-state produce IGST (verified against samples).
- Totals reconcile across the on-screen views (NFR-2).

**Risks**
- Domain rule gaps (B2CL threshold, HSN-B2C) surface here. *Mitigation:* scope to demonstrated rules; flag others as C with SME.
- Rounding drift between aggregation steps. *Mitigation:* apply the Sprint 0 rounding policy in one place only.

---

## Sprint 3 — Exports + design-system UI shell  → *Internal alpha*
**Goals**
- Produce filable outputs and dress the app in the design system.

**Deliverables**
- **Excel export** in the GST offline-utility sheet layout and **JSON export** in portal schema, both as renderers over the computed result (RPT-2/3, [ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)).
- Filename convention encoding GSTIN + frequency + period (RPT-4).
- Design-system UI shell: navigation rail, tenant/period bar, metric cards, data tables, status chips, tokens/typography from [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

**Acceptance criteria**
- Exported JSON for the Amazon subset is byte-meaningfully equivalent to the golden master (validates against schema and re-imports to portal format).
- On-screen, Excel, and JSON totals agree (RPT-8).
- UI matches design tokens (contrast, tabular numerals, spacing) on desktop.

**Risks**
- Schema conformance issues only caught at portal upload. *Mitigation:* validate against published schema; dry-run on portal with a test return.
- Excel template fidelity (summary blocks, sheet names). *Mitigation:* diff against the provided `output_data` workbook.

---

## Sprint 4 — Meesho & Flipkart adapters
**Goals**
- Reach full platform coverage with the proven spine.

**Deliverables**
- **Meesho adapter**: tcs_sales / tcs_sales_return netting + Tax_invoice_details join by suborder number for invoice/credit-note numbers (FR-9/15); CREDIT_DISCOUNT handling.
- **Flipkart adapter**: Sales Report + Cash Back Report; Sale/Return/Cancellation events; credit notes (FR-8/15).
- Section 14 (supplies through ECO u/s 52) per operator GSTIN (FR-27, REG-4).
- Multi-platform consolidation into one GSTR-1.

**Acceptance criteria**
- Meesho net sale reconciles to ₹34,664.77 (sales − returns); Flipkart and Amazon totals match summaries.
- B2CS total equals sum of per-platform net sales (₹46,119.05) (NFR-2).
- Section 14 shows all three operator GSTINs with correct tax split (golden master).

**Risks**
- Flipkart Cash Back credit-note treatment ambiguity (the +₹50.49 gap). *Mitigation:* SME decision recorded before sign-off.
- Meesho suborder-join edge cases (missing matches). *Mitigation:* explicit unmatched-row reporting.

---

## Sprint 5 — Manage Data + per-platform summaries  → *Private beta*
**Goals**
- Let users review, correct, and trust the data before filing.

**Deliverables**
- Invoice-level grids (B2C and B2B layouts), view/edit/delete of invoices and datasets (FR-20/21).
- Remove-buyer-GSTIN → B2C reclassification with confirmation dialog (FR-22, REG-8).
- Per-platform monthly summary (B2B/B2C/CDNR/Nil/HSN) (FR-23, RPT-6).
- Edits flow into computed result and exports consistently (FR-24); audit trail of edits (SEC-4).
- Onboarding for invited beta users.

**Acceptance criteria**
- Editing an invoice updates section figures and both exports consistently (FR-24, NFR-4).
- Removing a GSTIN moves the invoice from 4A to B2CS and updates totals.
- Every edit is recorded with who/what/when (SEC-4).
- Beta users complete a full month's filing prep unaided in a usability pass.

**Risks**
- Edits breaking reconciliation invariants. *Mitigation:* recompute-on-edit through the single path; invariant checks.
- Scope creep in the grid. *Mitigation:* limit to documented fields.

---

## Sprint 6 — Multi-tenancy & security hardening
**Goals**
- Make the product safe to run for many tenants with financial/PII data.

**Deliverables**
- Centrally enforced tenant scoping on every request and job ([ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md), SEC-1/2).
- Authentication + authorisation; tenant/period switcher backed by real isolation; accountant-manages-many-GSTINs flow (SCL-3, SEC-6).
- PII handling, retention/disposal controls on raw files (SEC-3/7), input-validation hardening (SEC-8), integrity controls (SEC-5).

**Acceptance criteria**
- A cross-tenant access attempt is provably blocked (test suite + pen-test of isolation).
- No query path can omit the tenant key (enforced centrally, verified).
- Retention policy applied to closed-period files; audit log immutable.
- Security review passes with no high-severity findings.

**Risks**
- Tenant leakage is the highest-severity product risk. *Mitigation:* central enforcement, automated isolation tests, external review.
- Retrofitting isolation late. *Mitigation:* scaffolded in Sprint 0; this sprint completes it.

---

## Sprint 7 — TCS reconciliation, accessibility, mobile, launch readiness  → *GA (India)*
**Goals**
- Close the last workflow (TCS), meet accessibility/mobile commitments, and ship.

**Deliverables**
- GST Portal TCS report upload + per-operator comparison view with match/mismatch chips and tolerance (FR-29/30/31, RPT-7).
- WCAG 2.1 AA pass: contrast, keyboard operability, redundant status encoding, focus states (DESIGN_SYSTEM §2.8).
- Mobile re-layout (tables→cards, bottom nav, pinned summary) (NFR / DESIGN_SYSTEM §2.9).
- Launch readiness: performance pass at filing-peak load (NFR-8, SCL-2), billing, support, runbooks.

**Acceptance criteria**
- Uploading the GST Portal TCS report produces a per-operator comparison; mismatches (e.g. Flipkart) are flagged with the discrepancy and tolerance.
- Accessibility audit meets AA; full keyboard path through upload→review→export.
- Core flows usable on a phone; load test sustains target peak concurrency within latency budget.

**Risks**
- TCS matching logic is under-specified (BUSINESS_UNDERSTANDING §7.1). *Mitigation:* finalise matching keys/tolerance with SME early in sprint.
- Filing-deadline load spike. *Mitigation:* load test against realistic peak; autoscaling validated.

---

## Sprint 8+ — Post-GA roadmap (not yet committed)
**Goals**
- Extend value without destabilising the filing path.

**Deliverables (candidate, prioritised later)**
- **Quarterly filing / IFF** path (SCL-4, BUSINESS_UNDERSTANDING §7.4).
- Deferred GSTR-1 sections as data demands: B2CL (5), CDNR (9B), HSN(B2C), nil/exempt (8), amendments (FR-28, C-items).
- **Direct integrations / GSP connectors** replacing manual upload behind the adapter interface (SCL-1/6, [ADR-0008](docs/adr/0008-platform-format-adapters.md)).
- **AI advisory features** (anomaly detection, reconciliation assist, NL queries) as isolated event consumers, never in the filing path ([ADR-0010](docs/adr/0010-ai-as-advisory-isolated-consumers.md)).
- Possible service extraction of ingestion/computation if scale demands ([ADR-0002](docs/adr/0002-modular-monolith-with-background-workers.md) revisit trigger).

**Acceptance criteria (per item, when scheduled)**
- Each new section/path validated against golden masters and SME-confirmed rules.
- AI output is advisory-only and cannot mutate a return (verified).

**Risks**
- Schema/regulatory drift over time (REG-12). *Mitigation:* versioned export module; monitoring of GSTN releases.
- Pulling AI into the critical path under delivery pressure. *Mitigation:* superseding ADR required before any such change.

---

## Cross-sprint risk register (standing)
| Risk | Owner area | Standing mitigation |
|---|---|---|
| GST domain ambiguity (§7 items) | Product + SME | Decisions logged before the dependent sprint; golden masters |
| Tenant data leakage | Security | Central enforcement, isolation tests, external review (Sprint 6) |
| Rounding/total drift | Engineering | Single computation path; one rounding policy (Sprint 0) |
| Platform format drift | Engineering | Per-platform adapters; fixture-driven tests |
| GSTN schema drift | Engineering | Versioned export module; schema validation in CI |
| Filing-deadline load spikes | Engineering | Independent worker scaling; load test (Sprint 7) |
