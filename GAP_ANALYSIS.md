# Gap Analysis — GST SaaS

> Expert review of [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md), [CANONICAL_DATA_MODEL.md](CANONICAL_DATA_MODEL.md), [DATABASE_DESIGN.md](DATABASE_DESIGN.md), and [TEST_STRATEGY.md](TEST_STRATEGY.md), conducted from three perspectives: **GST Consultant**, **E-commerce Tax Expert**, and **SaaS Architect**.
> **Purpose: identify gaps only — not to redesign.** No solutions are proposed beyond naming each gap.
> Severity: **[Blocker]** breaks correct filing for real users at launch · **[High]** wrong/incomplete for common cases · **[Med]** matters as you scale.

## Framing observation

The entire system is validated against a **single golden sample**: one Maharashtra seller (BLUDO GLOBAL LLP, 27ABGFB5693P1ZN), one month (May 2026), one tax rate (5%), one HSN (6505), all sales through e-commerce operators, no amendments, no cross-period activity. Most gaps below are code/domain paths that this sample never exercised — so they are simultaneously **domain gaps and test-coverage gaps**.

---

## 1. Missing GST scenarios

- **[Blocker] Multiple tax rates and cess untested.** Everything is 5% / HSN 6505. The first 0/12/18/28% product exercises B2CS rate-grouping, HSN aggregation, and rounding paths that have never run. The model permits it; nothing proves it works.
- **[Blocker] Cross-period credit notes.** A May return against an April invoice. The sample is self-contained within one month, so the suborder/invoice join works — but `CanonicalCreditNote.original_invoice_*` linking to a *prior period's* invoice, and netting it without double-counting, is unhandled and untested. Surfaces in **month 2**, not at launch.
- **[Blocker] Returns exceeding sales → negative net values** in B2CS and Table 14 for a state/operator. Common for new sellers. Portal/GSTR-8 handling of negatives and the reconciliation invariants (which assume positive sums) will misbehave.
- **[High] Bill-to / Ship-to place of supply (§10(1)(b)).** Amazon data carries both `Customer Bill To Gstid` and `Customer Ship To Gstid`, and bill-from / ship-to states differ. The model flattens POS to "buyer-GSTIN state (B2B) / delivery state (B2C)" — wrong when bill-to is a registered party in a third state.
- **[High] Reverse charge, SEZ, deemed exports, exports (with/without LUT).** `rchrg` is always "N"; `invoice_type` lists SEZ/DEEMED_EXPORT but with no scenario, no section 6A (exports), no LUT vs IGST-paid distinction. E-commerce sellers do export (e.g. Amazon Global).
- **[High] Shipping, gift-wrap, and discounts in valuation (§15).** Amazon rows carry shipping tax, gift-wrap tax, and `Item Promo Discount`; Meesho has `taxable_shipping`. Whether these add to / reduce taxable value (composite supply, post-sale discount rules) is not addressed — directly affects the taxable figure.
- **[High] Computed tax vs marketplace-reported tax.** The pipeline recomputes tax from taxable × rate; marketplaces round per-line differently. GSTR-1 must match the **invoices actually issued** (the marketplace's figures) or it won't tie to GSTR-8 and customer invoices. Which is authoritative is undecided — this is the root of the unresolved ₹50.49 Flipkart Cash Back gap, which still ships as a known-wrong number.
- **[Med] Nil-rated / exempt / non-GST (Table 8), advances (Table 11).** `exempt_8` is all zeros; real sellers have exempt SKUs.
- **[Med] §9(5) supplies (Table 14b / Table 15).** Only `clttx` (TCS u/s 52) is modeled. If a seller ever supplies notified 9(5) services through an ECO, missing.

## 2. Missing return types

- **[Blocker] GSTR-3B is absent.** GSTR-1 does **not** discharge liability — 3B does, and it's where tax is paid. Users who file GSTR-1 and assume they are done will **under-pay and incur interest/penalty**. The single most dangerous functional gap.
- **[Blocker] No purchase side / ITC (GSTR-2B reconciliation).** Marketplace **commission invoices carry 18% GST** (commissions are 15–30% of sale value) — large, claimable ITC. A sales-only tool does half the job; sellers will over-pay or churn.
- **[High] GSTR-1A** (amendment return, reintroduced Aug 2024) and **all amendment tables** (9A/9C/10/11 — B2B / B2C / CDN amendments). Listed as "open" in PROJECT_CONTEXT, but corrections happen every cycle; without them a wrong filing cannot be fixed in-tool.
- **[High] IFF for QRMP** quarterly filers. The profile offers "Quarterly" but IFF (monthly B2B upload in months 1–2 of a quarter) is not built → quarterly users hit a dead end.
- **[Med] GSTR-9 / 9C** annual return & reconciliation; **TDS credit (GSTR-7)** — the portal report's sheets 3/4 (TDS) are acknowledged, but `TCS_PORTAL_LINE` models only TCS fields, not the TDS deductor side.

## 3. Missing marketplace edge cases

- **[Blocker] Hardcoded ECO operator GSTINs are Maharashtra-only.** The sample pins Meesho/Amazon/Flipkart to **27-prefixed** GSTINs. Marketplaces have a **different GSTIN per state**; the correct one depends on the seller's state. A Karnataka seller gets **Table 14 wrong on day one** — likely the first production bug.
- **[Blocker] Amazon FBA / multi-state / multiple GSTINs.** The sample is MFN (Merchant Fulfilled, single Pune origin). FBA means stock in many states, **multiple seller GSTINs, and inter-state stock transfers between own GSTINs** (a taxable supply + e-way bills + delivery challans). None of this exists; the model assumes one GSTIN per run.
- **[Blocker] Direct / non-ECO sales (own website, Shopify, offline).** The whole flow assumes **every** sale routes through an ECO into Table 14. A seller with a website or offline counter cannot represent those sales correctly.
- **[High] Other marketplaces & sub-platforms.** JioMart, Myntra, Ajio, ONDC, and **Flipkart Shopsy** (the `Is Shopsy Order?` column — potentially a different TCS GSTIN). Only three adapters exist.
- **[High] Duplicate / overlapping uploads.** Same file twice, or overlapping date-range reports (an order shipped 31 May, returned 2 June appears in both months) → double counting. No dedup/idempotency on transaction identity is specified.
- **[Med] Partial shipments/returns, replacements (no-value), cancellations after invoicing,** foreign-currency exports (Amazon Global). Replacements are not sales; the transaction-type enum has no slot.

## 4. Missing compliance requirements

- **[Blocker] TCS rate effectively hardcoded at 0.5%.** It was **1% before 10 July 2024**. Any historical period computes wrong, and the next notification change requires a code deploy. Same problem for the **B2CL threshold** (historically ₹2.5L, being reduced to ₹1L) and **HSN digit-length** thresholds.
- **[High] No rule-set versioning by period.** GST rates, TCS rate, thresholds, and the **GSTN JSON schema (hardcoded GST3.1.6)** all change over time. Recomputing a prior period with today's rules produces a wrong return. `CanonicalComputedReturn` stores `schema_version` / `rounding_policy` but there is no period-effective rule engine behind them.
- **[High] Statutory retention is 6 years** (72 months from the annual-return due date, §36). The docs say "retention policy" but do not pin the legal minimum — and an **audit trail / edit log is a statutory requirement** for the LLP customer (MCA rules), which the audit model supports but does not claim to meet.
- **[High] No GSTIN validation against GSTN** (active/cancelled status; format + checksum). Cancelled-buyer handling is manual; there is no live status check, so stale B2B GSTINs slip through.
- **[Med] Direct filing needs GSP/ASP + EVC/DSC auth** and JSON encryption (note the empty `hash` field). The tool generates JSON for manual upload only; the `filed` status in the lifecycle overstates capability.
- **[Med] DPDP Act 2023** specifics (consent, data-principal rights) — only generic "PII" is referenced. **E-way bill / e-invoicing (≥₹5cr AATO)** generation and **invoice-number rules** (≤16 chars, unique per FY, consecutive) — the Table 13 series builder assumes clean ranges.

## 5. Future scaling risks

- **[High] Reference data and rules embedded, not configured.** Operator GSTINs, state codes, tax rates, TCS rate, thresholds, schema version — if any live in code, every notification is a deploy. Both a correctness and a velocity bottleneck.
- **[High] Deadline thundering herd.** A CA firm filing hundreds of GSTINs on the **11th** (GSTR-1) or **20th** (3B) concentrates nearly all load into a few days. Single Mumbai region, RDS connection limits under many Fargate workers, and **GSTN portal downtime near deadlines** are all unaddressed; no DR / failover.
- **[High] Silent adapter drift.** Marketplaces rename/add columns frequently. Without schema-detection that **fails loudly**, a format change mid-month corrupts computations rather than erroring — and the narrow golden test will not catch it.
- **[Med] Memory-bound Excel in Python.** Large sellers (lakhs of line items) can OOM workers; no chunking/streaming strategy is stated. The "always match expected" goal rests on one small sample, so coverage is too thin to trust other paths.
- **[Med] No HSN → rate master.** `rate` is trusted from the source file; a marketplace sending a wrong rate is garbage-in / garbage-out with no validation backstop.

## 6. Anything that would break after launch

Ranked by likelihood × blast radius:

1. **Maharashtra-only ECO GSTINs** → Table 14 wrong for every non-MH seller, immediately. **[Blocker]**
2. **GSTR-3B absence** → users under-pay tax believing GSTR-1 = filed. **[Blocker, dangerous]**
3. **Cross-period credit notes** → breaks in month 2 for anyone with returns against prior-month sales. **[Blocker]**
4. **TCS 0.5% / schema GST3.1.6 hardcoded** → wrong for historical periods; a GSTN schema bump rejects *all* users' JSON until redeploy. **[Blocker]**
5. **Non-5% rate or non-ECO / website sales** → unrepresentable or unverified the first time a real seller differs from the sample. **[High]**
6. **Returns > sales (negatives)** and **Bill-to / Ship-to** B2B → wrong POS / tax type, possible portal rejection. **[High]**
7. **Duplicate / overlapping uploads** → silent double counting. **[High]**
8. **Quarterly users** (offered in profile, IFF not built) → dead end. **[High]**
9. **Missing ITC / commission GST** → tool does half the job; churn risk. **[High]**
10. **Unresolved ₹50.49 Flipkart Cash Back** → ships as a known-wrong figure until decided. **[High]**

---

## Synthesis

The architecture and data model are sound for what they cover, but coverage is scoped to one idealized sample. The three things that would most embarrass a launch:

- **(a) Treating GSTR-1 as the whole job** — no GSTR-3B (liability/payment) and no ITC/purchase side.
- **(b) Hardcoded jurisdiction / rate / schema values** that are correct only for this exact seller and period (Maharashtra ECO GSTINs, 0.5% TCS, GST3.1.6).
- **(c) A single-month, single-rate test basis** hiding cross-period and multi-rate logic that does not yet exist.

These are gap identifications only; sequencing and remediation are out of scope for this review.
