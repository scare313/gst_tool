# Project Context — GST SaaS

> **Canonical onboarding document for future Claude sessions.** Read this first.
> It summarises six source documents; when detail is needed, go to the source:
> [BUSINESS_UNDERSTANDING.md](BUSINESS_UNDERSTANDING.md) · [REQUIREMENTS.md](REQUIREMENTS.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) · [SPRINT_PLAN.md](SPRINT_PLAN.md) · [docs/adr/](docs/adr/)
> Excludes implementation details by design. ~1,900 words.

---

## Product overview

A multi-tenant SaaS, launching in India, that prepares **GSTR-1** (the statutory monthly/quarterly statement of outward supplies) for e-commerce sellers who sell across **Meesho, Amazon, and Flipkart**. The seller (or their accountant) uploads each marketplace's sales/return reports; the tool consolidates them, classifies every transaction, computes the tax, and produces a filable GSTR-1 in both Excel and GST-Portal JSON formats. A separate flow reconciles platform-collected TCS against the GST Portal's "TDS and TCS credit received" report.

The repository currently contains **requirements and design artefacts plus real sample data** (`input_data/`, `output_data/`, `step_by_step.txt`) — there is **no application code yet**. The demonstration case throughout is seller **BLUDO GLOBAL LLP**, GSTIN **27ABGFB5693P1ZN** (Maharashtra, state code 27), return period **May 2026**, monthly filing. Those sample files and their expected outputs are the **golden masters** — the test oracle for all computation.

**Users** are sellers and accountants doing repetitive, deadline-driven, number-heavy work. They are less expert and more error-averse than, say, active stock traders, so the product favours density *with* guidance and error-prevention.

---

## Core workflow

1. **GST profile** — enter GSTIN, filing type (Monthly/Quarterly), return month, return year. This scopes the whole session.
2. **Import platform data** — upload prescribed reports per platform: Meesho (`tcs_sales.xlsx`, `tcs_sales_return.xlsx`, `Tax_invoice_details.xlsx`), Amazon (`MTR_B2B`, `MTR_B2C` CSVs), Flipkart (sales report xlsx). Each upload is validated and confirmed with a summary (success-record count + net/taxable sale value).
3. **Generate GSTR-1** — the tool consolidates everything into the statutory sections: **4A** (B2B), **5** (B2CL), **7** (B2CS), **8** (nil/exempt), **9B** (CDNR), **12** (HSN), **13** (documents issued), **14** (supplies through e-commerce operators u/s 52).
4. **Manage Data** — invoice-level grids (B2C and B2B layouts) to view, edit, or delete invoices and whole datasets; per-platform monthly summary (B2B/B2C/CDNR/Nil/HSN). Removing a cancelled buyer's GSTIN reclassifies that invoice from B2B to B2C.
5. **Export** — download GSTR-1 as Excel (GST offline-utility layout) and as portal JSON (schema observed: **GST3.1.6**).
6. **TCS reconciliation** (separate tab) — upload the GST Portal TCS report and compare, per e-commerce operator, against platform-derived TCS.

---

## Architecture summary

The recommended architecture is a **modular monolith with a queue-driven background worker tier**, deployed in a single **India region**, structured so the two heaviest seams (ingestion, computation) can later be peeled into standalone services without a rewrite.

Two realities drive the shape: (1) the workload is **bursty/bimodal** — quiet, then a sharp spike at filing deadlines; (2) **ingestion is the hard part, not serving** — uploads are large, format-fragile, and CPU/memory-bound, so they must run off the interactive request path.

Key structural elements:
- **Stateless web tier** + **separately autoscaled worker tier**; bursty peaks are absorbed by adding workers.
- **Asynchronous, queue-driven ingestion**: upload → object storage → queue → worker parses/normalises/computes; the UI polls job status.
- **Single transactional relational store** as the system of record for tenant, return, and normalised line-item data — chosen because financial correctness and reconciliation are simplest in one transactional context.
- **Object storage** holds raw uploaded files (for re-processing, audit, retention), separate from normalised data.
- **Per-platform adapters** isolate each marketplace's format behind a common interface emitting canonical line items.
- **Single computation path** feeds all renderers (on-screen report, Excel, JSON), behind a **versioned export module** so GSTN schema changes stay localised.

Alternatives — full service-oriented split (Option B) and serverless pipeline (Option C) — were rejected for launch: B pays present complexity/cost for future benefit; C's function size/time limits make large uploads fragile and distributed state harder to keep correct. Both remain documented revisit paths.

---

## ADR summary

Ten Architecture Decision Records (MADR format) in [docs/adr/](docs/adr/). Each is immutable once Accepted; change a decision only by a superseding ADR.

- **0001 — Record architecture decisions.** Use ADRs; capture rationale and revisit-triggers.
- **0002 — Modular monolith + background workers.** The core Option-A choice; rejects services/serverless for launch with a revisit trigger.
- **0003 — Asynchronous, queue-driven ingestion.** Large uploads processed off the request path; the queue is also the future integration seam.
- **0004 — Single transactional relational store.** One system of record so totals reconcile by construction and audit is centralised.
- **0005 — Logical multi-tenancy via a mandatory tenant key.** Row-level isolation, **enforced centrally** (not per query); physical isolation is a later escalation.
- **0006 — India data residency, single India region.** All data and processing in-country; track GSTN schema versions.
- **0007 — Object storage for raw uploads.** Keeps the transactional store lean; supports re-processing, audit, retention.
- **0008 — Per-platform format adapters.** Platforms evolve independently; new platforms and future GSP connectors are additive behind one interface.
- **0009 — Single computation path + versioned exports.** Renderers never re-derive tax figures; schema upgrades are contained.
- **0010 — AI as advisory, isolated event consumers.** AI reads data and emits advisory output only; **never** in the classify/compute/file path. Moving AI into that path requires a superseding ADR.

---

## Design principles

The UI takes its cues from **Zerodha** (clean, dense Indian financial UIs) but softens density and adds guidance for less-expert, error-averse tax users. Full tokens and components in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

1. **Numbers first** — tabular figures, right-aligned, fixed 2-decimal ₹ with Indian grouping; identical across screen/Excel/JSON.
2. **Summary-first, detail-on-demand** — every screen leads with reconciling totals, then expands to rows (mirrors the GSTR-1 section structure).
3. **Quiet canvas, meaningful colour** — neutral surface; one teal accent; semantic success/warning/danger reserved for reconciliation/validation status and **always paired with icon + label** (never colour alone).
4. **Trust through transparency** — show counts and what was netted/excluded/reclassified, and why; every total traces to its source.
5. **Prevent errors, then surface them** — validate on upload; destructive actions are explicit, confirmed, and audited.
6. **Flat navigation, keyboard-friendly** — persistent left rail (`Dashboard · Import · GSTR-1 · Manage Data · TCS Reconciliation · Settings`); always-visible tenant/period selector; ⌘K search.
7. **Responsive by re-layout** — tables become stacked cards on mobile; summary band stays pinned. Targets **WCAG 2.1 AA**.

---

## Sprint roadmap

2-week sprints; build the highest-risk **spine first** (ingest → classify → generate → export for one platform), then widen, then harden. Full criteria/risks in [SPRINT_PLAN.md](SPRINT_PLAN.md).

- **Sprint 0 — Foundations.** Environments (India), tenancy scaffold, canonical data models, golden-master fixtures; resolve domain blockers (rounding policy, state→POS map, "success record" rule, schema version) with a tax SME.
- **Sprint 1 — Ingestion spine (Amazon).** Async upload→parse pipeline + Amazon adapter; per-upload summaries.
- **Sprint 2 — Classification & computation (Amazon).** Single computation path; sections 4A/7/12/13; on-screen view.
- **Sprint 3 — Exports + UI shell → Internal alpha.** Excel + JSON renderers; design-system shell.
- **Sprint 4 — Meesho & Flipkart adapters.** Full platform coverage; section 14; consolidation.
- **Sprint 5 — Manage Data → Private beta.** Edit/delete grids, GSTIN→B2C reclassification, audit trail.
- **Sprint 6 — Multi-tenancy & security hardening.** Central tenant enforcement, auth, PII/retention, isolation tests.
- **Sprint 7 — TCS reconciliation, accessibility, mobile, load → GA (India).**
- **Sprint 8+ — Post-GA.** Quarterly/IFF, deferred sections (5/8/9B/HSN-B2C/amendments), GSP integrations, AI advisory.

Acceptance is anchored to sample numbers, e.g. Amazon B2C 23 records / ₹6,056.15; Meesho net ₹34,664.77; B2CS total ₹46,119.05.

---

## Key domain rules

These are GST rules observed in the sample data and encoded by the tool. Treat them as authoritative for the demonstrated flow; items marked *(open)* need SME confirmation.

- **B2B vs B2C** — a transaction with a buyer GSTIN is B2B (reported invoice-wise in 4A); otherwise B2C (aggregated in B2CS). Meesho data is entirely B2C in the sample.
- **Place of supply (POS)** — 2-digit state code, from the buyer GSTIN state (B2B) or customer delivery/ship-to state (B2C). Inputs use state *names* ("MAHARASHTRA", "IN-MH"); outputs use *codes* ("27").
- **Intra- vs inter-state tax** — POS = seller state (27) → **CGST + SGST split equally**; otherwise **IGST** at the full rate. Sample is single-rate **5%** on **HSN 6505** (caps/headgear), UQC PCS. Taxable value is tax-exclusive (invoice ÷ 1.05).
- **Returns and cancellations** — Amazon `Cancel` rows are zero-valued and excluded; `Refund` rows are negative credit notes; Meesho returns file is subtracted from the sales file; Flipkart Return/Cancellation events and Cash Back credit notes net against sales. **B2C credit notes are netted into B2CS**, not reported separately (CDNR/9B is for registered buyers, and is empty in the sample).
- **Documents issued (13)** — invoice and credit-note **serial ranges per numbering series**, with total and cancelled counts. Meesho `CREDIT_DISCOUNT` entries are reported as credit notes.
- **E-commerce operators (14, u/s 52)** — one row per **operator GSTIN** (Meesho 27AARCM9332R1CO, Amazon 27AAICA3918J1CT, Flipkart 27AACCF0683K1CS — *the operator's, not the seller's*), with net supply value and tax split. Operators collect **TCS at 0.5%** (0.25% CGST + 0.25% SGST intra; 0.5% IGST inter).
- **Cancelled buyer GSTIN** — remove the GSTIN and report the invoice as B2C.
- **Reconciliation invariant** — B2CS taxable total = sum of per-platform net sales; HSN taxable = matching section total; on-screen = Excel = JSON.
- **Period/format** — `fp` = MMYYYY; FY runs April–March (May 2026 → FY 2026-27); JSON dates DD-MM-YYYY.
- *(open)* B2CL threshold (5), CDNR construction (9B), HSN-B2C reporting rules/turnover thresholds, nil/exempt (8), amendments, advances, the exact TCS matching keys/tolerance, and the Flipkart **+₹50.49** Cash Back discrepancy treatment — all undemonstrated; confirm before building.

---

## Important constraints

- **Launch in India** — data residency in-country; rupee/locale handling; alignment with GSTN portal and its schema cadence.
- **Multi-tenant, financial data** — strict per-GSTIN isolation is the **highest-severity risk**; confidentiality, integrity, audit trail, and retention are mandatory. One accountant may manage many seller GSTINs.
- **Large Excel/CSV uploads** — multi-sheet workbooks and ~85-column CSVs, sometimes with broken sheet-dimension metadata and unrounded float values; ingestion must be tolerant, off-request, and idempotent.
- **Correctness over cleverness** — totals must reconcile across all outputs under one rounding policy; tax computation must be deterministic and auditable. This is why a single transactional store and single computation path were chosen.
- **Bursty load** — capacity must flex around filing deadlines.
- **Built for the future without paying for it now** — pluggable adapters, a versioned export module, and an event backbone keep direct **integrations** (GSP/marketplace connectors) and **AI** (advisory-only) additive. AI must never enter the filing path; the service split and physical tenant isolation are documented but deferred with explicit revisit triggers.

---

## How to use this document

- Start here, then drill into the named source file for any section.
- The ADRs are the **decision record** — respect them; propose changes via a new superseding ADR, don't silently diverge.
- The sample files in `input_data/` and `output_data/` are the **source of truth** for expected behaviour — validate against them.
- When you hit an *(open)* domain question, surface it and seek confirmation rather than guessing; correctness in a statutory product matters more than speed.
