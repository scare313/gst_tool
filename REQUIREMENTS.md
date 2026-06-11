# Requirements — GST Tool

> Derived from [BUSINESS_UNDERSTANDING.md](BUSINESS_UNDERSTANDING.md).
> Scope: preparation of GSTR-1 for an Indian e-commerce seller selling through Meesho, Amazon, and Flipkart, plus TCS reconciliation against the GST Portal.
> This document states **what** the system must do and the constraints it must satisfy. It deliberately avoids **how** (no technology, design, or implementation choices).

Requirement IDs: `FR` functional, `NFR` non-functional, `REG` regulatory, `RPT` reporting, `SCL` scalability, `SEC` security.
Priority: **M** must-have (demonstrated in the sample flow), **S** should-have, **C** could-have / clarify (depends on an open question in BUSINESS_UNDERSTANDING §7).

---

## 1. Functional Requirements

### 1.1 GST profile & return period
- **FR-1 (M)** The system shall let the user specify the return context: GSTIN, file type (Monthly or Quarterly), return month, and return year.
- **FR-2 (M)** The system shall validate the GSTIN format and derive the seller's state from its first two digits.
- **FR-3 (M)** The system shall scope a working session to a single seller GSTIN and a single return period.
- **FR-4 (S)** The system shall reject or warn when an uploaded file's GSTIN or period does not match the selected profile.

### 1.2 Platform data import
- **FR-5 (M)** The system shall accept uploads of the prescribed platform reports: Meesho `tcs_sales`, `tcs_sales_return`, and `Tax_invoice_details`; Amazon `MTR_B2B` and `MTR_B2C`; and the Flipkart sales report.
- **FR-6 (M)** The system shall parse each platform's native layout (CSV for Amazon, multi-sheet workbooks for Meesho/Flipkart) including their distinct column names and value formats.
- **FR-7 (M)** The system shall, on each successful upload, display a confirmation summary stating the count of accepted records and the net/taxable sale value for that file.
- **FR-8 (M)** The system shall recognise each platform's transaction-type markers — Amazon `Shipment`/`Refund`/`Cancel`, Flipkart `Sale`/`Return`/`Cancellation`, Meesho sales vs returns files — and treat them according to the rules below.
- **FR-9 (M)** The system shall join Meesho invoice/credit-note numbers from `Tax_invoice_details` to the TCS sale/return rows (which carry no invoice number) via the suborder number.
- **FR-10 (S)** The system shall report files that cannot be parsed or that contain no valid records, with a reason the user can act on.

### 1.3 Classification & computation
- **FR-11 (M)** The system shall classify each transaction as B2B when a buyer GSTIN is present and B2C otherwise.
- **FR-12 (M)** The system shall determine place of supply (POS) from the buyer GSTIN state (B2B) or the customer delivery/ship-to state (B2C), expressed as the 2-digit state code.
- **FR-13 (M)** The system shall apply the intra-state vs inter-state tax split: CGST + SGST (split equally) when POS equals the seller's state, otherwise IGST.
- **FR-14 (M)** The system shall normalise customer state names and codes from all input formats (e.g. "MAHARASHTRA", "Telangana", "IN-MH") to the canonical 2-digit POS code.
- **FR-15 (M)** The system shall net returns and refunds against sales: Meesho returns file against sales file, Amazon `Refund` (credit-note) rows against shipments, Flipkart return/cancellation events and Cash Back credit notes against sales.
- **FR-16 (M)** The system shall exclude zero-valued cancellations from reported supply values.
- **FR-17 (M)** The system shall aggregate B2C supplies by POS and tax rate for B2CS reporting, and keep B2B supplies invoice-wise.
- **FR-18 (M)** The system shall compute taxable value, IGST, CGST, SGST, and (where applicable) cess for every reportable line.
- **FR-19 (S)** The system shall support multiple tax rates and multiple HSN codes (the sample is single-rate/single-HSN but the rule must generalise).

### 1.4 Manage Data (review & correction)
- **FR-20 (M)** The system shall present invoice-level grids for review: a B2C layout (Date, Inv. No., State, Taxable, IGST, SGST, CGST, Invoice, Rate) and a B2B layout (with GSTIN in place of State).
- **FR-21 (M)** The system shall allow the user to view, edit, and delete individual invoices and entire platform datasets.
- **FR-22 (M)** The system shall let the user remove a buyer's GSTIN from an invoice, after which that invoice is reclassified and reported as B2C.
- **FR-23 (M)** The system shall display a per-platform monthly summary (B2B Sales, B2C Sales, CDNR, Nil Rated, HSN).
- **FR-24 (S)** The system shall reflect manual edits consistently in the generated report and exports.

### 1.5 GSTR-1 generation
- **FR-25 (M)** The system shall generate a GSTR-1 report populating, at minimum: 4A (B2B Regular), 7 (B2CS), 12 (HSN), 13 (Documents Issued), and 14 (supplies through e-commerce operators u/s 52).
- **FR-26 (M)** The system shall build section 13 as serial-number ranges per numbering series with total and cancelled counts, treating Meesho `CREDIT_DISCOUNT` entries as credit notes.
- **FR-27 (M)** The system shall build section 14 with one row per e-commerce operator GSTIN, carrying net supply value and the IGST/CGST/SGST split.
- **FR-28 (C)** The system shall populate B2CL (5), CDNR (9B), HSN(B2C), nil-rated/exempt (8), and amendment sections when the corresponding data is present (rules pending — BUSINESS_UNDERSTANDING §7).

### 1.6 TCS reconciliation
- **FR-29 (M)** The system shall accept upload of the GST Portal "TDS and TCS credit received" report for the selected period.
- **FR-30 (M)** The system shall compare platform-collected TCS against the GST Portal TCS credit (per e-commerce operator) and present the comparison.
- **FR-31 (C)** The system shall flag mismatches and indicate the discrepancy (matching keys, tolerance, and follow-up action pending — BUSINESS_UNDERSTANDING §7.1).

---

## 2. Non-Functional Requirements

- **NFR-1 Usability (M)** The workflow shall follow the documented step order (profile → import → generate → manage → export → reconcile) and confirm each upload with an immediate, human-readable summary.
- **NFR-2 Accuracy (M)** Computed totals shall reconcile across views and against source files (e.g. B2CS total equals the sum of per-platform net sales; HSN taxable equals the matching section total).
- **NFR-3 Rounding consistency (M)** The system shall apply a single, documented rounding/truncation policy to monetary values, consistent between on-screen figures, the Excel export, and the JSON export.
- **NFR-4 Data integrity (M)** Manual edits shall not corrupt source records; the system shall keep an auditable distinction between imported and edited data.
- **NFR-5 Transparency (S)** Where transactions are excluded, netted, or reclassified, the user shall be able to see why (counts and reasons).
- **NFR-6 Tolerance to input variation (M)** The system shall handle the platforms' unrounded float values, differing state representations, multi-sheet files, and broken sheet-dimension metadata without data loss.
- **NFR-7 Reliability (S)** A failed or malformed upload shall not discard previously imported, valid platform data for the session.
- **NFR-8 Performance (S)** Import, generation, and export shall complete within a few seconds for a typical monthly volume (low hundreds of records per platform per month, per the sample).
- **NFR-9 Maintainability of format mappings (S)** Platform-specific column layouts shall be defined declaratively so a format change in one platform does not affect others.
- **NFR-10 Portability (C)** Exports shall be directly consumable by the GST Portal and common spreadsheet software without manual fix-up.

---

## 3. Regulatory Requirements

- **REG-1 (M)** Outputs shall conform to the statutory GSTR-1 structure, with the tax-period code `fp` in MMYYYY form and dates in the formats the portal expects (DD-MM-YYYY in JSON).
- **REG-2 (M)** The JSON export shall conform to a supported GST Portal schema version (sample observed: GST3.1.6) so it can be filed directly.
- **REG-3 (M)** Inter-state supplies shall be taxed as IGST and intra-state supplies as CGST + SGST in equal halves, per GST law.
- **REG-4 (M)** Supplies made through e-commerce operators shall be reported under section 14 (u/s 52) against the operator's GSTIN, distinct from the seller's GSTIN.
- **REG-5 (M)** TCS collected by operators u/s 52 (0.5%; 0.25% CGST + 0.25% SGST intra-state, 0.5% IGST inter-state) shall be reconcilable against the GST Portal "TCS credit received" (GSTR-8-sourced) report.
- **REG-6 (M)** B2B supplies shall be reported invoice-wise; B2C supplies shall be reported as state-wise/rate-wise aggregates, per GSTR-1 rules.
- **REG-7 (M)** Documents issued (invoices and credit notes) shall be reported as serial ranges with totals and cancellations under section 13.
- **REG-8 (S)** Where a buyer's GST registration is cancelled, the supply shall be reportable as B2C.
- **REG-9 (C)** Where applicable, e-invoicing (IRN) data shall be carried through; the seller's e-invoicing applicability depends on turnover thresholds (not triggered in the sample).
- **REG-10 (C)** HSN summary digit-length and B2C HSN reporting obligations shall follow the turnover-based thresholds in force for the period (rule pending — BUSINESS_UNDERSTANDING §7.7).
- **REG-11 (S)** UTGST shall be handled for union-territory places of supply where the inputs carry UTGST (Amazon/Flipkart include UTGST columns).
- **REG-12 (S)** The system shall keep pace with applicable GSTR-1 schema/version changes so filings remain valid over time.

---

## 4. Reporting Requirements

- **RPT-1 (M)** The system shall produce an on-screen GSTR-1 report showing, per section, record counts, taxable value, IGST/CGST/SGST, and invoice/total values.
- **RPT-2 (M)** The system shall export the GSTR-1 as an Excel workbook laid out in the GST offline-utility section structure (B2B/SEZ/DE, B2CL, B2CS, CDNR, HSN-B2B, HSN-B2C, exempt, ECO, docs), each sheet carrying its summary block plus detail rows.
- **RPT-3 (M)** The system shall export the GSTR-1 as portal-format JSON containing the b2b, b2cs, hsn, supeco (e-commerce), and doc_issue structures with the required keys.
- **RPT-4 (M)** Export file names shall encode GSTIN, filing frequency, and period (e.g. `GSTR1_<GSTIN>_<monthly|quarterly>_<MMYYYY>`).
- **RPT-5 (M)** The system shall present per-upload confirmation summaries (success record count and net/taxable sale value) for each imported file.
- **RPT-6 (M)** The system shall present per-platform monthly summaries (B2B Sales, B2C Sales, CDNR, Nil Rated, HSN) in the Manage Data view.
- **RPT-7 (M)** The system shall present the TCS comparison between platform-collected TCS and the GST Portal TCS credit report, per operator.
- **RPT-8 (S)** On-screen totals and the two export formats shall agree for the same return.
- **RPT-9 (C)** The system shall surface reconciliation discrepancies (e.g. upload-summary count vs reported records; platform-figure vs section total) for user review.

---

## 5. Scalability Requirements

- **SCL-1 (M)** The system shall support adding further e-commerce operators/platforms beyond the initial three without changing the core classification and reporting logic.
- **SCL-2 (S)** The system shall handle monthly volumes well above the sample (low hundreds of records per platform) — at least into the tens of thousands of line items per return — without loss of accuracy.
- **SCL-3 (S)** The system shall support multiple seller GSTINs and multiple return periods (e.g. for an accountant managing many clients), keeping each return's data isolated.
- **SCL-4 (S)** The system shall accommodate the quarterly filing path (including any IFF/period-aggregation behaviour) in addition to monthly.
- **SCL-5 (C)** The system shall tolerate additional GSTR-1 sections, tax rates, HSN codes, and union-territory POS values as scope grows.
- **SCL-6 (C)** The system shall absorb evolving platform export formats and GST schema versions over time without rework of unrelated platforms.

---

## 6. Security Requirements

- **SEC-1 (M)** The system shall protect the confidentiality of the financial and tax data it processes (sales, GSTINs, buyer details, tax amounts), restricting access to the authorised user for a given GSTIN.
- **SEC-2 (M)** The system shall keep each seller GSTIN's data isolated so one client's data is never exposed in another's session.
- **SEC-3 (M)** The system shall handle personally identifiable information present in inputs (buyer names, delivery pincodes/states, buyer GSTINs) in accordance with applicable data-protection obligations.
- **SEC-4 (S)** The system shall maintain an audit trail of manual edits before filing (what changed, and on which invoice).
- **SEC-5 (S)** The system shall protect the integrity of uploaded files and generated outputs against unauthorised modification between upload and export.
- **SEC-6 (S)** The system shall require authenticated access before any return data can be viewed, edited, generated, or exported.
- **SEC-7 (C)** The system shall apply appropriate retention and disposal controls to imported reports and generated returns once a filing period is closed.
- **SEC-8 (C)** The system shall validate inputs defensively so that malformed or hostile file content cannot compromise processing.

---

## Traceability to open questions

The following requirements are marked **C** because they depend on clarifications listed in [BUSINESS_UNDERSTANDING.md](BUSINESS_UNDERSTANDING.md) §7: FR-28, FR-31, REG-9, REG-10, RPT-9, SCL-5, SCL-6, SEC-7, SEC-8. They should be confirmed before being treated as committed scope.
