# Canonical Data Model — GST SaaS

> The **platform-agnostic contract** at the heart of the system. Per-platform adapters ([ADR-0008](docs/adr/0008-platform-format-adapters.md)) parse Meesho/Amazon/Flipkart/GST-Portal files and emit these structures; the single computation path ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)) consumes them and produces `CanonicalComputedReturn`, which every renderer (screen, Excel, JSON) reads. See [DATABASE_DESIGN.md](DATABASE_DESIGN.md) for persistence and [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) for domain context.
> **Specification only — no code.** Types are conceptual.

## Conventions

**Type vocabulary** — `String`, `Integer`, `Boolean`, `Date` (calendar date), `Timestamp` (instant), `UUID`, `Decimal(p,s)` (fixed precision; **never floating point** for money — NFR-3), `Enum{…}`, `List<T>`, `Map<K,V>`, `Reference<Entity>`. `Money` ≡ `Decimal(14,2)` in INR. `Rate` ≡ `Decimal(5,2)` percent. `Required` = must be present and non-null.

**Shared validation primitives** (referenced as *VP-n* below):
- **VP-1 GSTIN** — 15 chars: 2-digit state code + 10-char PAN + 3 trailing chars; checksum-valid; first 2 digits ∈ valid state codes.
- **VP-2 State code (POS)** — 2-digit string in the official GST state-code list.
- **VP-3 HSN** — 4/6/8-digit numeric string; valid for the applicable turnover.
- **VP-4 Period code** — `MMYYYY`; month 01–12; consistent with the filing.
- **VP-5 Money** — `Decimal(14,2)`, rounded by the one documented policy; sign rules per structure.
- **VP-6 Tax-split consistency** — if `supply_type = INTRA` then `igst = 0` and `cgst = sgst` (split equally) and `cgst + sgst ≈ taxable × rate / 100`; if `INTER` then `cgst = sgst = 0` and `igst ≈ taxable × rate / 100`. Tolerance = the documented rounding epsilon.
- **VP-7 Operator GSTIN** — a known e-commerce operator's GSTIN (the **operator's**, not the seller's).

**Universal invariants** (hold across all structures):
1. Every structure carries the owning `tenant_id` and `filing_id` (isolation — [ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md)).
2. All monetary figures use VP-5; totals must reconcile across structures (NFR-2).
3. `supply_type` is derived from POS vs seller state, never taken on trust.

---

## 1. CanonicalDataset

The normalised result of ingesting **one platform** for one filing (e.g. all Amazon B2C rows). Container + confirmation summary (RPT-5/6).

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `dataset_id` | UUID | yes | unique | Identity of this parsed dataset version |
| `tenant_id` | UUID | yes | VP isolation | Owning tenant |
| `filing_id` | UUID | yes | exists | Filing (GSTIN + period) this belongs to |
| `platform` | Enum{MEESHO, AMAZON_B2B, AMAZON_B2C, FLIPKART, GST_PORTAL_TCS} | yes | known platform | Source marketplace/report |
| `source_upload_ids` | List<UUID> | yes | ≥1 | Raw uploads parsed into this dataset (Meesho needs 2–3 files) |
| `seller_gstin` | String | yes | VP-1; matches filing GSTIN | The seller the data belongs to |
| `period_code` | String | yes | VP-4; matches filing | Return period |
| `transactions` | List<CanonicalTransaction> | yes | each valid | All normalised line events |
| `success_records` | Integer | yes | ≥0; = count of accepted records | Confirmation count shown to user |
| `rejected_records` | Integer | yes | ≥0 | Rows that failed parsing/validation |
| `net_or_taxable_sale` | Money | yes | VP-5; = Σ accepted taxable (net of returns where platform reports net) | Headline figure in upload summary |
| `summary_b2b` / `summary_b2c` / `summary_cdnr` / `summary_nil` / `summary_hsn` | Money | yes | VP-5; reconcile to transactions | Per-platform Manage-Data summary (RPT-6) |
| `is_current` | Boolean | yes | one current per (filing, platform) | Re-uploads supersede prior versions |
| `parsed_at` | Timestamp | yes | — | When ingestion produced this |

**Rules:** `success_records` = count of `transactions` not flagged excluded. `net_or_taxable_sale` must equal the sum implied by `transactions` (after netting), giving an upload-summary vs detail cross-check.

---

## 2. CanonicalTransaction

The **atomic normalised line event** — the unifying record every adapter emits. One transaction is a single taxable line of an invoice or credit note (sale, return, refund, or cancellation). It is the editable source of truth (Manage Data edits these).

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `transaction_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` / `dataset_id` | UUID | yes | exist | Ownership |
| `platform` | Enum (as above) | yes | — | Origin |
| `document_type` | Enum{INVOICE, CREDIT_NOTE} | yes | — | Which document this line belongs to |
| `transaction_type` | Enum{SALE, RETURN, REFUND, CANCEL} | yes | — | Event nature; SALE→invoice, RETURN/REFUND→credit note, CANCEL→excluded |
| `invoice_no` | String | conditional | required unless CANCEL | Invoice number (e.g. `IN-4`, `hdkml27168`) |
| `invoice_date` | Date | conditional | within/near period; ≤ today | Invoice date |
| `credit_note_no` | String | conditional | required if document_type=CREDIT_NOTE | Credit note id (e.g. `CN-1`, `LYAEFC627…`) |
| `credit_note_date` | Date | conditional | ≥ original invoice date | Credit note date |
| `original_invoice_ref` | String | optional | — | Links a credit note to its invoice |
| `buyer_gstin` | String | optional | VP-1 if present | **Presence ⇒ B2B; absence ⇒ B2C** |
| `buyer_name` | String | optional | — | Registered buyer name (B2B) |
| `pos_state_code` | String | yes | VP-2 | Place of supply (buyer-GSTIN state for B2B, delivery state for B2C) |
| `customer_state_raw` | String | optional | — | Original state text from source (audit/trace) |
| `supply_type` | Enum{INTRA, INTER} | yes | derived: INTRA iff pos = seller state | Drives tax split |
| `hsn_code` | String | yes | VP-3 | Goods classification (sample: 6505) |
| `uqc` | String | yes | valid UQC (e.g. PCS) | Unit of quantity |
| `quantity` | Decimal(12,3) | yes | ≥0 (negative not allowed; sign carried by transaction_type) | Units |
| `rate` | Rate | yes | ∈ allowed GST rates | GST rate % (sample: 5.00) |
| `taxable_value` | Money | yes | VP-5; ≥0 for SALE, the magnitude for RETURN/REFUND | Tax-exclusive value (invoice ÷ (1+rate)) |
| `igst` / `cgst` / `sgst` | Money | yes | VP-5; VP-6 | Tax split |
| `cess` | Money | yes | VP-5; ≥0 (0 in sample) | Compensatory cess |
| `invoice_value` | Money | yes | ≈ taxable + taxes | Gross line/invoice value |
| `tcs_igst` / `tcs_cgst` / `tcs_sgst` | Money | optional | VP-5; ≈ taxable × 0.5% split | TCS collected by operator (u/s 52) |
| `ecommerce_operator` | Reference<CanonicalOperatorSummary> | yes | VP-7 | Operator through which the supply was made |
| `source_reference` | String | yes | non-empty | Order/suborder/shipment id back to the raw row (traceability) |
| `sign` | Enum{POSITIVE, NEGATIVE} | yes | NEGATIVE iff RETURN/REFUND | How the line affects totals |
| `is_excluded` | Boolean | yes | true iff CANCEL or zero-valued | Excluded from reported values |
| `is_manually_edited` | Boolean | yes | — | Distinguishes corrected from imported (NFR-4, audit) |

**Rules:** A `CANCEL` is `is_excluded = true`, zero-valued, and contributes only to document-cancellation logic. A `RETURN`/`REFUND` carries `sign = NEGATIVE` and nets against sales of the same classification. `supply_type` and `pos_state_code` must be consistent (VP-6). Removing `buyer_gstin` reclassifies the transaction B2B→B2C (audited reclassification).

---

## 3. CanonicalInvoice

A **document-level outward supply** grouping one or more SALE transactions sharing an invoice number. Used for B2B (4A) invoice-wise reporting and as the reference unit for B2C.

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `invoice_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `invoice_no` | String | yes | unique per (seller, series) | Document number |
| `invoice_date` | Date | yes | within/near period | Issue date |
| `platform` | Enum | yes | — | Source |
| `classification` | Enum{B2B, B2C} | yes | B2B iff buyer_gstin present | Reporting bucket |
| `buyer_gstin` | String | conditional | VP-1; required iff B2B | Registered recipient |
| `buyer_name` | String | optional | — | Recipient name |
| `pos_state_code` | String | yes | VP-2 | Place of supply |
| `supply_type` | Enum{INTRA, INTER} | yes | VP-6 | Tax split basis |
| `invoice_type` | Enum{REGULAR, SEZ, DEEMED_EXPORT} | yes | REGULAR in sample | GSTR-1 invoice type ("R") |
| `reverse_charge` | Boolean | yes | false in sample | Reverse charge applicability ("N") |
| `line_items` | List<Reference<CanonicalTransaction>> | yes | ≥1; all SALE | Constituent lines |
| `total_taxable_value` | Money | yes | VP-5; = Σ lines | Invoice taxable total |
| `total_igst` / `total_cgst` / `total_sgst` / `total_cess` | Money | yes | VP-5; VP-6 | Tax totals |
| `invoice_value` | Money | yes | ≈ taxable + tax | Gross invoice value |
| `ecommerce_operator_gstin` | String | yes | VP-7 | Operator (e-commerce GSTIN column) |
| `irn` | String | optional | present only if e-invoiced | E-invoice reference (empty in sample) |

**Rules:** B2B invoices are reported individually in 4A; B2C invoices feed the B2CS aggregation (§ CanonicalComputedReturn) and are not listed individually unless they exceed the B2CL threshold *(threshold open — confirm with SME)*. POS for B2B derives from `buyer_gstin` state; for B2C from delivery state.

---

## 4. CanonicalCreditNote

A **document-level reduction** of a prior supply (return/refund/discount). Feeds CDNR (9B) for registered buyers, or nets into B2CS for unregistered buyers.

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `credit_note_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `credit_note_no` | String | yes | unique per series | Note number |
| `credit_note_date` | Date | yes | ≥ original invoice date | Note date |
| `note_type` | Enum{CREDIT, DEBIT} | yes | CREDIT in sample | Note direction |
| `note_sub_type` | Enum{RETURN, REFUND, DISCOUNT} | yes | maps Meesho CREDIT_DISCOUNT→DISCOUNT | Reason |
| `platform` | Enum | yes | — | Source |
| `classification` | Enum{B2B, B2C} | yes | B2B iff buyer_gstin present | CDNR vs B2CS-netting |
| `buyer_gstin` | String | conditional | VP-1; required iff B2B | Registered recipient (CDNR) |
| `original_invoice_no` | String | optional | — | Linked invoice |
| `original_invoice_date` | Date | optional | ≤ credit_note_date | Linked invoice date |
| `pos_state_code` | String | yes | VP-2 | Place of supply |
| `supply_type` | Enum{INTRA, INTER} | yes | VP-6 | Tax split basis |
| `taxable_value` | Money | yes | VP-5; stored as positive magnitude, applied negatively | Value being reversed |
| `igst` / `cgst` / `sgst` / `cess` | Money | yes | VP-5; VP-6 | Tax reversed |
| `note_value` | Money | yes | ≈ taxable + tax | Gross note value |
| `ecommerce_operator_gstin` | String | yes | VP-7 | Operator |

**Rules:** B2C credit notes are **netted into B2CS**, not reported separately (the sample CDNR is empty). B2B credit notes populate CDNR (9B) *(construction rules open — confirm with SME)*. Meesho `CREDIT_DISCOUNT` and `CREDIT NOTE` both map here and both count toward section-13 credit-note series.

---

## 5. CanonicalHSNSummary

Aggregation of supplies by **HSN + rate**, split into B2B and B2C scopes (section 12).

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `hsn_summary_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `scope` | Enum{B2B, B2C} | yes | — | Which HSN table (hsn_b2b / hsn_b2c) |
| `hsn_code` | String | yes | VP-3 | Goods classification |
| `description` | String | optional | — | HSN description |
| `uqc` | String | yes | valid UQC | Unit of quantity |
| `total_quantity` | Decimal(14,3) | yes | ≥0 | Net quantity (after returns) |
| `rate` | Rate | yes | ∈ allowed rates | GST rate |
| `total_value` | Money | yes | VP-5 | Gross value |
| `taxable_value` | Money | yes | VP-5; = Σ matching transactions | Net taxable value |
| `igst` / `cgst` / `sgst` / `cess` | Money | yes | VP-5; VP-6 in aggregate | Tax totals |
| `record_count` | Integer | yes | ≥1 | Distinct HSN/rate rows |

**Rules:** Grouped by (`scope`, `hsn_code`, `rate`). The B2B HSN summary's taxable total must equal the 4A total (sample: ₹569.52). HSN-B2C population obligation and digit-length depend on turnover *(open — confirm with SME)*.

---

## 6. CanonicalOperatorSummary

Per **e-commerce operator** supply summary (section 14, u/s 52). One row per operator GSTIN.

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `operator_summary_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `nature_of_supply` | Enum{ECO_52} | yes | — | Supplies through ECO u/s 52 |
| `operator_gstin` | String | yes | VP-7; ≠ seller GSTIN | Operator's GSTIN |
| `operator_name` | String | yes | — | Operator (Meesho/Amazon/Flipkart) |
| `platform` | Enum | yes | maps to operator | Source platform |
| `net_value_of_supplies` | Money | yes | VP-5; = net taxable via this operator | Section-14 net value |
| `igst` / `cgst` / `sgst` / `cess` | Money | yes | VP-5 | Tax on those supplies |
| `flag` | Enum{N, A} | yes | N (new) in sample | New vs amended record |

**Rules:** `net_value_of_supplies` aggregates all transactions whose `ecommerce_operator` matches, net of returns. Sample values: Meesho ₹34,664.77, Amazon ₹6,625.67, Flipkart ₹5,398.13. The summed section-14 net value must reconcile to the B2CS + B2B totals attributable to those operators.

---

## 7. CanonicalTCSRecord

A single **TCS data point**, used on both sides of reconciliation: platform-derived (from sales/return files) and portal-reported (from the GST Portal report).

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `tcs_record_id` | UUID | yes | unique | Identity |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `source` | Enum{PLATFORM, GST_PORTAL} | yes | — | Which side of the comparison |
| `operator_gstin` | String | yes | VP-7 | Operator who collected TCS |
| `period_code` | String | yes | VP-4 | GSTR-8 / collection period |
| `gross_value` | Money | yes | VP-5; ≥0 | Gross supplies value |
| `supplies_returned` | Money | yes | VP-5; ≥0 | Value of returns |
| `net_value` | Money | yes | VP-5; = gross − returned | Net supplies |
| `tcs_igst` / `tcs_cgst` / `tcs_sgst` | Money | yes | VP-5; ≈ net × 0.5% split (0.25/0.25 intra, 0.5 inter) | Tax collected at source |
| `pos_state_code` | String | optional | VP-2 | Place of supply (portal report) |
| `remarks` | String | optional | — | Portal remarks |
| `source_reference` | String | yes | — | Upload/row trace |

**Rules:** A `PLATFORM` record is built from the platform TCS columns; a `GST_PORTAL` record from the uploaded portal report. Reconciliation pairs the two by `operator_gstin` + `period_code` and compares `net_value`/tax within tolerance *(matching keys & tolerance open — confirm with SME)*.

---

## 8. CanonicalComputedReturn

The **complete computed GSTR-1** for a filing — the single canonical result the renderers consume. Immutable snapshot; regenerating produces a new version ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)).

| Field | Type | Required | Validation | Business meaning |
|---|---|---|---|---|
| `computed_return_id` | UUID | yes | unique | Identity of this computed version |
| `tenant_id` / `filing_id` | UUID | yes | exist | Ownership |
| `seller_gstin` | String | yes | VP-1 | Filer |
| `period_code` | String | yes | VP-4 | `fp` (MMYYYY) |
| `financial_year` | String | yes | Apr–Mar; consistent with period | e.g. 2026-27 |
| `filing_type` | Enum{MONTHLY, QUARTERLY} | yes | — | Frequency |
| `schema_version` | String | yes | supported version (e.g. GST3.1.6) | Target portal schema |
| `rounding_policy` | String | yes | the one documented policy | Applied to all money |
| `b2b_4a` | List<CanonicalInvoice> | yes | each B2B; VP-6 | Section 4A invoice-wise |
| `b2cl_5` | List<CanonicalInvoice> | yes | large inter-state B2C (empty in sample) | Section 5 |
| `b2cs_7` | List<{supply_type, pos_state_code, rate, taxable_value, igst, cgst, sgst, cess, operator_gstin?}> | yes | aggregated by POS+rate; VP-6 | Section 7 B2CS |
| `cdnr_9b` | List<CanonicalCreditNote> | yes | B2B notes (empty in sample) | Section 9B |
| `exempt_8` | {nil_rated, exempted, non_gst} (Money each) | yes | VP-5; zeros in sample | Section 8 |
| `hsn_12` | List<CanonicalHSNSummary> | yes | B2B + B2C scopes | Section 12 |
| `eco_14` | List<CanonicalOperatorSummary> | yes | one per operator | Section 14 |
| `docs_13` | List<{nature, serial_from, serial_to, total_number, cancelled, net_issued}> | yes | per series; counts ≥0 | Section 13 documents issued |
| `tcs_reconciliation` | List<{operator_gstin, platform_net, portal_net, difference, status}> | optional | per operator | TCS comparison result |
| `totals` | {taxable, igst, cgst, sgst, cess, invoice_value} (Money each) | yes | VP-5; reconcile to sections | Headline reconciling figures |
| `result_hash` | String | yes | content hash | Reproducibility/audit |
| `generated_at` | Timestamp | yes | — | Generation instant |
| `is_current` | Boolean | yes | one current per filing | Active version |

**Reconciliation invariants (must all hold):**
1. `b2cs_7` taxable total = Σ per-platform net B2C sales (sample: ₹46,119.05).
2. `hsn_12` (B2B scope) taxable = `b2b_4a` taxable (sample: ₹569.52).
3. Σ `eco_14` net value = total net supplies routed through operators (B2B + B2C attributable).
4. `docs_13` net_issued counts equal the number of distinct invoices/credit notes in `b2b_4a`/`b2cs_7`/`cdnr_9b`.
5. `totals` equal the section-wise sums; on-screen, Excel, and JSON all derive from this object only.

---

## Lineage (how the structures relate)

```
Raw platform files
        │  (per-platform adapter — ADR-0008)
        ▼
CanonicalDataset ──contains──▶ CanonicalTransaction[]
        │                            │ group by document
        │                ┌───────────┴───────────┐
        │                ▼                       ▼
        │        CanonicalInvoice        CanonicalCreditNote
        │                └───────────┬───────────┘
        │   (single computation path — ADR-0009)
        ▼                            ▼
CanonicalOperatorSummary   CanonicalHSNSummary   CanonicalTCSRecord
        └──────────────┬───────────────┴────────────────┘
                        ▼
              CanonicalComputedReturn ──▶ renderers (screen / Excel / JSON)
```

Items marked *(open)* depend on unresolved domain questions in [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) §"Key domain rules" and [BUSINESS_UNDERSTANDING.md](BUSINESS_UNDERSTANDING.md) §7; the model holds the fields but the rules need SME confirmation before they are treated as committed.
