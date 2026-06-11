# Business Understanding — GST Tool

> Analysis of `step_by_step.txt`, all sample files in `input_data/`, and the expected outputs in `output_data/`.
> Demonstration case: seller **BLUDO GLOBAL LLP**, GSTIN **27ABGFB5693P1ZN** (Maharashtra), return period **May 2026**, monthly filing.
> This document deliberately contains **no architecture or technology proposals**.

---

## 1. Business Workflow

The tool automates preparation of **GSTR-1** (the monthly/quarterly statement of outward supplies) for an Indian e-commerce seller who sells through multiple marketplaces, plus a follow-up **TCS reconciliation** against the GST Portal.

### Step 1 — GST profile setup
The user enters:
- GST No. (GSTIN)
- File Type: **Monthly** or **Quarterly**
- Return Month
- Return Year

### Step 2 — Import platform data
For each marketplace the user downloads prescribed reports (the spec documents the exact download path inside each seller panel) and uploads them:

| Platform | Files uploaded | Source path (per spec) |
|---|---|---|
| Meesho | `tcs_sales.xlsx`, `tcs_sales_return.xlsx` | Meesho Panel → Payments → Download GST Reports |
| Meesho | `Tax_invoice_details.xlsx` (extracted from a ZIP; only the Excel is uploaded) | Meesho Panel → Payments → Tax Invoice |
| Amazon | `MTR_B2C` CSV | Reports → Manage Taxes → GST Monthly Reports → Merchant Tax Report (B2C) |
| Amazon | `MTR_B2B` CSV | Same path, Merchant Tax Report (B2B) |
| Flipkart | Sales report XLSX | Reports Center → Request New Report → Tax Reports → Sales report |

After each upload the tool validates the file and displays a confirmation summary:

| Upload | Success Records | Value shown |
|---|---|---|
| Meesho | 193 | Net Sale ₹34,664.77 |
| Amazon B2C | 23 | Taxable Sale ₹6,056.15 |
| Amazon B2B | 2 | Taxable Sale ₹569.52 |
| Flipkart | 49 | Taxable Sale ₹5,398.13 |

### Step 3 — Generate GSTR-1 report
On "Generate Report" the tool consolidates all platform data into the GSTR-1 sections (sample-month figures shown):

- **4A — B2B Regular**: 2 records, taxable ₹569.52, IGST ₹28.48, invoice value ₹598.00
- **7 — B2CS (Others)**: 30 records, taxable ₹46,119.05, IGST ₹2,062.51, CGST ₹121.73, SGST ₹121.73, invoice ₹48,425.00
- **12 — HSN**: 1 record (HSN 6505), taxable ₹569.52, IGST ₹28.48
- **13 — Documents Issued**: serial-number ranges and counts of invoices and credit notes per platform series
- **14 — Supplies made through E-Commerce Operators u/s 52**: one row per operator GSTIN (Meesho, Amazon, Flipkart) with net supply value and tax split

### Step 4 — Manage Data (review & correction)
- Invoice-level grid for B2C (`Date, Inv. No., State, Taxable, IGST, SGST, CGST, Invoice, Rate, Edit`) and for B2B (same with `GSTIN` instead of `State`).
- Any field of any invoice is editable; invoices and whole platform datasets can be viewed, edited, or deleted.
- **Special rule:** if a buyer's GSTIN has been cancelled, the user removes the GST number from the invoice and it is then treated as **B2C**.
- A per-platform monthly summary is shown with columns `B2B Sales | B2C Sales | CDNR | Nil Rated | HSN`.

### Step 5 — Export
The generated GSTR-1 can be downloaded as:
- **Excel** — a workbook mirroring the GST offline-utility template (sheets: `b2b,sez,de`, `b2cl`, `b2cs`, `cdnr`, `hsn(b2b)`, `hsn(b2c)`, `exemp`, `eco`, `docs`)
- **JSON** — GST Portal upload format (observed `"version": "GST3.1.6"`), ready for direct filing on the portal

### Step 6 — TCS Report Comparison (separate tab)
The user downloads the draft **"TDS and TCS credit received"** report from the GST Portal (Services → Returns → TDS and TCS credit received → Select Period → Prepare Online → Preview Draft) and uploads it, so the tool can compare portal-reported TCS credits against the TCS data derived from the platform files. *(The spec documents the upload step only; the comparison logic itself is not specified — see §7.)*

---

## 2. Actors

| Actor | Role |
|---|---|
| **Seller / taxpayer** (e.g. BLUDO GLOBAL LLP, GSTIN 27ABGFB5693P1ZN) | Primary user: configures the GST profile, downloads/uploads reports, reviews and corrects data, files the output |
| **Tax preparer / accountant** | Implied alternate user performing the same flow on the seller's behalf |
| **E-commerce operators** (Meesho 27AARCM9332R1CO, Amazon 27AAICA3918J1CT, Flipkart 27AACCF0683K1CS) | Sources of sales/return data; collect TCS u/s 52 on the seller's supplies and file GSTR-8 |
| **B2B buyers** | GST-registered recipients (e.g. 29AADFA1246R1Z4, 32AEOFS9241R1Z5) whose purchases must be reported invoice-wise |
| **B2C buyers** | Unregistered consumers; reported only as state-wise aggregates |
| **GST Network / GST Portal (GSTN)** | Consumer of the exported JSON; source of the TDS/TCS credit-received report; ultimate validator of the return |
| **The GST tool itself** | Validates uploads, classifies and aggregates transactions, generates GSTR-1, performs TCS comparison |

---

## 3. Inputs

### 3.1 User-entered
- GSTIN, file type (Monthly/Quarterly), return month, return year
- Manual edits in Manage Data (field edits, invoice deletion, removal of cancelled buyer GSTINs)

### 3.2 Meesho — `tcs_sales.xlsx` / `tcs_sales_return.xlsx` (one sheet named by supplier ID)
Columns: `identifier, sup_name, gstin, sub_order_num, order_date, hsn_code, quantity, gst_rate, total_taxable_sale_value, tax_amount, total_invoice_value, taxable_shipping, end_customer_state_new, enrollment_no, [cancel_return_date — returns file only], manifest_date, transaction_type, eco_tcs_gstin, financial_year, month_number, supplier_id`
- Sample: 175 sale rows (taxable ₹39,337.15) and 18 return rows (taxable ₹4,672.38). Values are unrounded floats (e.g. 241.9047619…). Customer state is a **state name**, not a code. `eco_tcs_gstin` carries Meesho's operator GSTIN.

### 3.3 Meesho — `Tax_invoice_details.xlsx` (sheet `Invoice_Info`)
Columns: `Type, Order Date, Suborder No., Product Description, HSN, Invoice No.`
- `Type` values in sample: `INVOICE` (193), `CREDIT NOTE` (47), `CREDIT_DISCOUNT` (16). Provides the invoice/credit-note numbers (series `hdkml27…`, `hdkml27C…`, `hdkml27CM…`) that the TCS files lack; joins to them via suborder number.

### 3.4 Amazon — `MTR_B2B` / `MTR_B2C` CSVs (~85 columns)
Key fields: Seller Gstin, Invoice Number/Date, **Transaction Type (`Shipment`, `Refund`, `Cancel`)**, Order/Shipment IDs, Quantity, Item Description, ASIN, **HSN/SAC**, SKU, ship-from and **ship-to city/state/postal code**, Invoice Amount, **Tax Exclusive Gross**, Total Tax Amount, **CGST/SGST/UTGST/IGST rates and tax amounts** (item, shipping, gift-wrap split), promo discounts, **TCS CGST/SGST/UTGST/IGST rates and amounts**, fulfilment channel, payment method, **Credit Note No/Date** (populated on Refunds), and B2B-only fields: **Customer Bill To Gstid**, Buyer Name, IRN number/status/date.
- `Cancel` rows are zero-valued with no invoice number. `Refund` rows carry negative amounts and a credit-note number (e.g. `CN-1`).

### 3.5 Flipkart — sales report XLSX
- Sheet **`Sales Report`** (~60 columns): Seller GSTIN, Order ID/Item ID, product, FSN, SKU, **HSN Code**, **Event Type/Sub Type (`Sale/Sale`, `Return/Return`, `Return/Cancellation`)**, order type, fulfilment type, dates, quantity, ship-from state (`IN-MH`), pricing breakdown (price before/after discount, shipping), **Taxable Value**, legacy CST/VAT/Luxury-Cess columns, **IGST/CGST/SGST rates & amounts**, **TCS IGST/CGST/SGST rates & amounts, Total TCS Deducted**, **Buyer Invoice ID/Date/Amount** (series `LWAEU4B27…`), customer billing/delivery pincode & **state (name)**, Shopsy flag, TDS rate/amount, IRN, **Business Name / Business GST Number** (B2B fields, `NA` in sample).
- Sheet **`Cash Back Report`**: credit/debit notes (Document Type `Credit Note`, **Credit Note ID** series `LYAEFC627…`) with taxable value, IGST/CGST/SGST, TCS fields, delivery state.
- A `Help` sheet (ignored).

### 3.6 GST Portal — TDS/TCS credit received XLSX (e.g. `27ABGFB5693P1ZN_MAY_2026.xlsx`)
- Sheet `1&2`: header info — financial year, tax period, GSTIN, legal/trade name, ARN, filing status, generation date.
- Sheet `3`: TDS credit received (deductor GSTIN, period, taxable value, document details, IGST/CGST/SGST deducted).
- Sheet `4`: amendments to TDS credit received.
- Sheet `5`: **TCS credit received** — `GSTIN of e-commerce operator, Tax period of GSTR-8, Gross value, Supplies returned, Net value, tax collected (Integrated/Central/State), POS, Remarks`.
- Sheet `6`: amendments to TCS credit received.
- The sample contains headers only (no data rows yet for the period at generation time).

---

## 4. Outputs

### 4.1 On-screen
- **Per-upload confirmation**: "File uploaded successfully" with Success Record count and Net/Taxable Sale total.
- **GSTR-1 report tables** for sections 4A, 7, 12, 13, 14 with record counts, taxable value, IGST/CGST/SGST, invoice totals, and a per-row Option (download/action) column.
- **Manage Data views**: invoice-level editable grids (B2C and B2B layouts) and per-platform monthly summaries (`B2B Sales, B2C Sales, CDNR, Nil Rated, HSN`).
- **TCS comparison view** (platform TCS vs GST Portal report — details unspecified).

### 4.2 GSTR-1 Excel export — `GSTR1_<GSTIN>_<monthly|quarterly>_<MMYYYY>.xlsx`
Workbook shaped like the GST offline-tool template; each sheet has a summary block plus detail columns:
- `b2b,sez,de` (4A/4B/6B/6C): Recipient GSTIN/Name, Invoice Number/Date/Value, Place Of Supply, Reverse Charge, Applicable % of Tax Rate, Invoice Type, E-Commerce GSTIN, Rate, Taxable Value, Cess
- `b2cl` (5): large inter-state B2C invoices (empty in sample)
- `b2cs` (7): Type (OE), Place Of Supply, Rate, Taxable Value, Cess, E-Commerce GSTIN — 30 data rows in sample
- `cdnr` (9B): credit/debit notes to registered buyers (headers present, empty in sample)
- `hsn(b2b)` and `hsn(b2c)` (12): HSN, Description, UQC, Quantity, Total Value, Rate, Taxable Value, IGST/CGST/SGST/Cess
- `exemp` (8): nil-rated / exempt / non-GST (zeros in sample)
- `eco` (14): Nature of Supply, operator GSTIN/name, net value, IGST/CGST/SGST/Cess
- `docs` (13): Nature of Document, Sr. No. From/To, Total Number, Cancelled

### 4.3 GSTR-1 JSON export — `GSTR1_returns_<GSTIN>_<monthly|quarterly>_<MMYYYY>.json`
GST Portal upload schema (observed structure):
- Root: `gstin`, `fp` ("052026"), `version` ("GST3.1.6"), `hash`
- `b2b`: per recipient `ctin` → invoices (`inum`, `idt` DD-MM-YYYY, `val`, `pos` 2-digit code, `rchrg` "N", `inv_typ` "R") → items (`num` 501, `txval`, `rt`, `iamt`, `csamt`)
- `b2cs`: aggregates by POS+rate; `sply_ty` INTER (with `iamt`) vs INTRA (with `camt`+`samt`), `typ` "OE"
- `hsn.hsn_b2b`: `hsn_sc`, `uqc` "PCS", `qty`, `rt`, `txval`, `iamt/camt/samt/csamt`
- `supeco.clttx`: per operator `etin`, `suppval`, `igst/cgst/sgst/cess`, `flag` "N"
- `doc_issue.doc_det`: `doc_num` 1 (invoices) / 5 (credit notes) with serial ranges, `totnum`, `cancel`, `net_issue`

---

## 5. GST Domain Rules (observed / encoded in the data)

1. **B2B vs B2C classification** — a transaction with a buyer GSTIN (Amazon `Customer Bill To Gstid`, Flipkart `Business GST Number`) is B2B; otherwise B2C. Meesho data has no buyer-GSTIN field and is entirely B2C in the sample.
2. **B2B reporting (4A)** — invoice-wise, grouped by recipient GSTIN (`ctin`), with POS taken from the recipient's GSTIN state code (first 2 digits), reverse charge "N", invoice type "R" (Regular).
3. **B2C reporting (7 / B2CS)** — aggregated by **place of supply (2-digit state code) and tax rate**, not invoice-wise. POS is derived from the customer's delivery/ship-to state. The 30 B2CS rows = 29 inter-state POS rows + 1 intra-state row (POS 27).
4. **B2CL (5)** — separate section exists for large inter-state B2C invoices (empty here; the threshold rule is not stated in the spec).
5. **Intra- vs inter-state tax split** — when POS equals the seller's state (27): **CGST + SGST**, split equally (e.g. 2.5% + 2.5%); otherwise **IGST** at the full rate (5%). The exported JSON encodes this as `sply_ty` INTRA (`camt`/`samt`) vs INTER (`iamt`).
6. **Tax rate / HSN** — sample is single-rate: 5% GST on HSN 6505 (caps/headgear), UQC "PCS". Taxable value = invoice value ÷ 1.05 (tax-exclusive basis).
7. **Returns and cancellations**
   - Amazon `Cancel` rows are zero-valued and excluded from values (but counted in document cancellation logic only via missing serials; sample shows `cancel: 0`).
   - Amazon `Refund` rows are negative-valued credit notes (CN-series) netted against sales.
   - Meesho returns file is subtracted from the sales file: ₹39,337.15 − ₹4,672.38 = **₹34,664.77** "Net Sale".
   - Flipkart `Return/Return` and `Return/Cancellation` events carry negative values inside the Sales Report; the Cash Back Report holds further credit notes.
   - B2C credit notes are **netted into B2CS** rather than reported separately (CDNR is for registered recipients only; CDNR is 0.00 across all platforms in the sample).
8. **B2CS cross-check** — section 7 taxable ₹46,119.05 = Meesho net ₹34,664.77 + Amazon B2C ₹6,056.15 + Flipkart ₹5,398.13.
9. **HSN summary (12)** — split into HSN(B2B) and HSN(B2C) sheets per the current GSTR-1 template; the sample JSON populates only `hsn_b2b` (taxable ₹569.52 matching section 4A).
10. **Documents issued (13)** — invoice and credit-note **serial ranges per numbering series** (one series per platform/document type) with total counts and cancelled counts; `CREDIT_DISCOUNT` entries (Meesho `…CM…` series) are reported as Credit Notes.
11. **Supplies through e-commerce operators u/s 52 (14)** — one row per operator **GSTIN (the operator's, not the seller's)** with net supply value and IGST/CGST/SGST; all three operators are Maharashtra-registered (27-prefix GSTINs). Operators collect **TCS at 0.5%** (0.25% CGST + 0.25% SGST intra-state; 0.5% IGST inter-state), visible in the Amazon/Flipkart/Meesho TCS columns.
12. **Cancelled buyer GSTIN** — business rule from the spec: if the buyer's GST registration is cancelled, remove the GSTIN from the invoice and report it as B2C.
13. **TCS reconciliation** — operator-collected TCS (from platform files) should match the GST Portal "TCS credit received" report (GSTR-8 data: gross value, supplies returned, net value, tax collected per operator).
14. **E-invoicing fields** — IRN columns exist in Amazon B2B and Flipkart data but are empty/`NA` in the sample (seller below the e-invoicing threshold).
15. **Period encoding** — return period `fp` = MMYYYY; financial year runs April–March (May 2026 → FY 2026-27); JSON dates are DD-MM-YYYY.

---

## 6. Assumptions

1. **Single seller GSTIN per run** — all files belong to one GSTIN, which matches the profile GSTIN (27ABGFB5693P1ZN everywhere in the sample).
2. **Seller state = Maharashtra (27)** — the intra/inter split logic in the sample depends on it; the rule presumably generalizes to the GSTIN's state code.
3. **Exactly three marketplaces** (Meesho, Amazon split B2B/B2C, Flipkart) and their current export formats; the tool assumes these column layouts stay stable.
4. **All sales go through e-commerce operators** — no direct/offline sales channel appears in the workflow; every supply lands in section 14.
5. **Single tax rate and single HSN in the sample** — multi-rate/multi-HSN behavior is inferred, not demonstrated.
6. **B2C credit notes are netted into B2CS** rather than reported in CDNUR (the sample has no unregistered-credit-note section at all).
7. **Meesho "Net Sale" is post-returns**, while Amazon/Flipkart upload summaries show gross-ish "Taxable Sale" — terminology differs per platform and the tool reconciles internally.
8. **Meesho invoice numbers come from `Tax_invoice_details.xlsx`** joined to the TCS files via suborder number (the TCS files have no invoice-number column).
9. **State names map to 2-digit POS codes** — inputs use names ("MAHARASHTRA", "Telangana", "IN-MH"); outputs use codes ("27"); the tool maintains the mapping.
10. **Rounding** — platform values are unrounded floats; exports show 2-decimal values; the rounding/truncation policy is inferred from the samples only.
11. **No exports, SEZ, deemed exports, nil-rated, exempt, advances or amendments** in scope for the demonstrated flow (sheets exist in the template but are empty).
12. **Quarterly filing** is offered in the profile but only the monthly flow is demonstrated.
13. **The JSON targets schema version GST3.1.6**, assumed current for the portal.
14. **Uploaded files are for the selected return period** — no evidence of cross-period validation in the spec.

---

## 7. Missing / Open Questions

### Workflow gaps
1. **TCS comparison logic** — the spec ends at uploading the GST Portal report. How are rows matched (per operator GSTIN per period)? What tolerance applies? What is shown on mismatch, and what action follows (amend GSTR-1? raise with the operator)?
2. **Upload validation rules** — what makes a record a "Success Record"? How are duplicates, wrong-period rows, wrong-GSTIN rows, or malformed files handled and reported? (Note: Amazon B2C shows 23 success records from 24 shipment invoices + 1 refund + 12 cancels — the exact counting rule needs confirmation.)
3. **Re-upload / correction cycle** — can a platform's data be replaced after edits? Do manual edits survive regeneration of the report?
4. **Quarterly flow** — IFF (Invoice Furnishing Facility) vs quarterly GSTR-1 behavior, period aggregation, and file naming are unspecified.

### Domain rules needing confirmation
5. **B2B credit notes (CDNR, 9B)** — template sheet exists but the sample has none; the construction rule (note type, original-invoice linkage) is unconfirmed.
6. **B2CL threshold** — section 5 sheet exists; the invoice-value threshold for large inter-state B2C invoices and its handling are unspecified.
7. **HSN summary rules** — when must HSN(B2C) be populated, at what digit length (4 vs 6 per turnover), and how are quantity/UQC derived per platform (Meesho TCS files have quantity; the invoice-details file does not)?
8. **Nil-rated/exempt (8), advances (11), amendments (9A/10), exports (6A)** — all absent from the sample; in or out of scope?
9. **Cancelled-documents counting** — when do cancellations contribute to `cancel`/`Cancelled` counts in section 13 (sample shows 0 cancelled in JSON but `Total Cancelled: 2` in the Excel docs sheet header — needs reconciliation)?
10. **Flipkart Cash Back Report treatment** — the ₹50.49 difference between the Sales Report sum (₹5,347.64) and the displayed Taxable Sale (₹5,398.13) equals the Cash Back credit-note taxable values; the intended sign/treatment of these "bank offer share" credit notes must be confirmed.
11. **Meesho `CREDIT_DISCOUNT`** — confirmed reported as credit notes in section 13, but their value treatment in B2CS/section 14 is not explicit.
12. **Shipping taxable value (Meesho `taxable_shipping`)** — whether it is included in `total_taxable_sale_value` or must be added is not documented (sample totals suggest it is already excluded from "Net Sale").

### Non-functional / scope unknowns
13. Multi-GSTIN / multi-client support (for accountants), user accounts, and data persistence across months.
14. Error handling and user messaging for failed uploads or schema drift in platform exports.
15. Which GSTR-1 JSON schema version(s) must be supported going forward, and how schema upgrades are handled.
16. Audit trail for manual edits (who changed what before filing).
17. Handling of B2B buyers whose GSTIN is cancelled **mid-period** (the spec's manual rule) — should the tool detect this automatically (e.g. via GSTIN validation) or rely on the user?
18. State-name normalization edge cases (e.g. "IN-MH", "Dadra & Nagar Haveli", union territories with UTGST — UTGST columns exist in Amazon/Flipkart data but the output schema only shows CGST/SGST/IGST).
