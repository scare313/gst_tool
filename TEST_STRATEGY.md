# Test Strategy — GST SaaS

> Goal: **generated outputs must always match the expected outputs.** Every layer of testing exists to protect that one promise.
> Anchored to the real sample files in `input_data/` and the expected outputs in `output_data/`. References [CANONICAL_DATA_MODEL.md](CANONICAL_DATA_MODEL.md), [REQUIREMENTS.md](REQUIREMENTS.md), and [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md).
> **Specification only — no code.** Tests are described as given/when/then with concrete expected values.

## 1. Guiding principles

1. **Golden masters are the source of truth.** The committed sample inputs and their expected GSTR-1 outputs (`output_data/GSTR1_*.xlsx`, `output_data/GSTR1_returns_*.json`) are the oracle. A change that alters generated output must either match the existing golden master or come with a deliberate, reviewed golden-master update.
2. **Determinism.** Same inputs + same rule-set version ⇒ byte-identical canonical output every run. No time/locale/ordering nondeterminism (sort orders fixed; money rounded by the one documented policy).
3. **Exact money equality after rounding.** Comparisons are exact to 2 decimals once the rounding policy is applied — *not* "approximately equal." The only tolerance is the documented rounding epsilon used when validating that a computed split equals taxable × rate (VP-6).
4. **Test the contract, not the implementation.** Assert on the canonical structures and the rendered files, so tests survive refactors and the eventual monolith→services split.
5. **Every open domain rule is pinned by a test that encodes the *decided* answer** — once an SME confirms a `(open)` rule, a golden master locks it so it can never silently drift.

## 2. Test levels (pyramid)

| Level | Scope | Speed | Oracle |
|---|---|---|---|
| Unit | Pure functions (classification, POS mapping, tax split, rounding, series-range building) | fast, many | hand-specified values |
| Adapter | One platform's file → `CanonicalDataset` | fast, fixture-driven | per-platform expected datasets |
| GST calculation | `CanonicalTransaction[]` → section aggregates | fast | hand-specified + sub-totals |
| Export validation | `CanonicalComputedReturn` → Excel/JSON | medium | schema + golden files |
| Golden master (E2E) | Raw files → final Excel + JSON | slower, few | `output_data/` files |

The pyramid is wide at the bottom (cheap unit tests catch most regressions) and narrow at the top (a handful of full E2E golden runs prove the whole chain).

## 3. Fixture catalog & golden masters

**Primary fixtures (committed, real data):**

| Fixture | File | Key facts to assert against |
|---|---|---|
| Amazon B2B | `MTR_B2B-MAY-2026….csv` | 2 records; taxable ₹569.52; buyers `29AADFA1246R1Z4` (IN-4), `32AEOFS9241R1Z5` (IN-6); HSN 6505; 5% IGST; inter-state |
| Amazon B2C | `MTR_B2C-MAY-2026….csv` | 23 success records; taxable ₹6,056.15; mix of Shipment/Cancel/Refund; intra (2.5%+2.5%) and inter (5% IGST); refund `CN-1` reverses `IN-8` (negative line); invoice series IN-1…IN-26 |
| Flipkart | `…_1781193544000.xlsx` | Sales Report 45 rows (34 Sale, 7 Return/Cancellation, 4 Return/Return); Cash Back Report 4 credit notes (`LYAEFC627…`); displayed taxable ₹5,398.13; series `LWAEU4B27…` |
| Meesho sales | `tcs_sales.xlsx` | 175 rows; taxable ₹39,337.15 |
| Meesho returns | `tcs_sales_return.xlsx` | 18 rows; taxable ₹4,672.38 |
| Meesho invoices | `Tax_invoice_details.xlsx` | 257 rows: 193 INVOICE, 47 CREDIT NOTE, 16 CREDIT_DISCOUNT; series `hdkml27…`, `hdkml27C…`, `hdkml27CM…` |
| GST Portal TCS | `27ABGFB5693P1ZN_MAY_2026.xlsx` | Sheets 1&2/3/4/5/6; header-only in sample; legal name BLUDO GLOBAL LLP; FY 2026-27; May-2026 |

**Golden outputs (committed):**
- `output_data/GSTR1_27ABGFB5693P1ZN_monthly_052026.xlsx` — sheets: `b2b,sez,de`, `b2cl`, `b2cs`, `cdnr`, `hsn(b2b)`, `hsn(b2c)`, `exemp`, `eco`, `docs`.
- `output_data/GSTR1_returns_27ABGFB5693P1ZN_monthly_052026.json` — `b2b`, `b2cs` (30 rows), `hsn.hsn_b2b`, `supeco.clttx` (3 operators), `doc_issue`.

**Derived sub-fixtures** (carved from the above for focused tests): single-invoice slices, one intra + one inter B2C row, the refund pair (`IN-8` + `CN-1`), a cancelled-invoice-number case (`IN-23`), and the Flipkart Cash Back set.

**Golden master maintenance:** golden files are immutable except via a reviewed "update golden" change that states *why* the expected output changed (rule decision, schema bump). Each update records the rule-set/schema version.

## 4. Unit tests

Pure, deterministic, no I/O. Representative cases with concrete expectations:

- **B2B/B2C classification** — buyer GSTIN present ⇒ B2B; absent/blank ⇒ B2C. Edge: GSTIN removed by user ⇒ reclassified B2C (and audited).
- **POS derivation & state normalisation** — "MAHARASHTRA"→`27`, "Telangana"→`36`, "IN-MH"→`27`, "ANDHRA PRADESH"→`37`; unknown name ⇒ rejected with reason. Buyer-GSTIN-state vs delivery-state precedence (B2B uses GSTIN state).
- **Intra/inter determination** — POS `27` (= seller state) ⇒ INTRA; any other ⇒ INTER.
- **Tax split (VP-6)** — taxable ₹284.76 @5% INTER ⇒ IGST ₹14.24, CGST=SGST=0. Same @5% INTRA ⇒ CGST ₹7.12, SGST ₹7.12, IGST=0. Assert `cgst == sgst` for intra.
- **Rounding policy** — unrounded float `241.9047619…` ⇒ documented 2-dp result; verify half-up vs truncation per decided policy; verify summation order doesn't change the rounded total.
- **Taxable-from-gross** — gross ₹299 @5% ⇒ taxable ₹284.76 (÷1.05).
- **TCS computation** — net ₹284.76 @0.5% INTER ⇒ TCS IGST ₹1.42; @ INTRA ⇒ TCS CGST ₹0.71 + SGST ₹0.71.
- **Document-series range builder** — list of invoice numbers ⇒ from/to ranges with totals and cancelled counts (see §6 series tests).
- **Sign handling** — RETURN/REFUND ⇒ NEGATIVE; CANCEL ⇒ excluded/zero.
- **Period & FY** — `052026` ⇒ FY `2026-27`; date format DD-MM-YYYY in JSON.

## 5. Adapter tests (per platform)

Each adapter test feeds the **real platform fixture** and asserts the produced `CanonicalDataset`. ([ADR-0008](docs/adr/0008-platform-format-adapters.md))

**Amazon B2C adapter:**
- Parses 23 success records; `net_or_taxable_sale` = ₹6,056.15.
- `Cancel` rows ⇒ `is_excluded = true`, zero-valued, no invoice number.
- `Refund` row `IN-8`/`CN-1` ⇒ `document_type = CREDIT_NOTE`, `sign = NEGATIVE`, negative taxable.
- Intra rows (e.g. Maharashtra delivery) carry CGST+SGST; inter rows carry IGST.
- HSN `6505`, rate `5.00`, operator = Amazon `27AAICA3918J1CT`.

**Amazon B2B adapter:**
- 2 records; taxable ₹569.52; `buyer_gstin` populated; `classification = B2B`; POS from buyer GSTIN state (29, 32) ⇒ INTER; IRN empty.

**Flipkart adapter:**
- Sales Report: 34 Sale + 7 Return/Cancellation + 4 Return/Return correctly typed; cancellations excluded, returns negative.
- Cash Back Report: 4 credit notes (`LYAEFC627…`) parsed; their taxable sums (≈₹50.49) accounted per the decided treatment.
- Net taxable resolves to ₹5,398.13 (the displayed figure), validating Sales-Report-sum (₹5,347.64) + Cash-Back treatment.
- Multi-sheet workbook with broken sheet-dimension metadata is parsed without data loss (NFR-6).

**Meesho adapter:**
- Joins `Tax_invoice_details` invoice/credit-note numbers to `tcs_sales`/`tcs_sales_return` rows by suborder number (FR-9); unmatched rows reported, not silently dropped.
- Net sale = 39,337.15 − 4,672.38 = **₹34,664.77**.
- `CREDIT NOTE` (47) and `CREDIT_DISCOUNT` (16) both map to `CanonicalCreditNote`; series `hdkml27C…` / `hdkml27CM…`.
- All B2C (no buyer GSTIN); operator = Meesho `27AARCM9332R1CO`.

**GST Portal TCS adapter:**
- Reads sheets 3/4/5/6; extracts header (legal name, FY, period); sample yields **zero** TCS data rows (header-only) without error.
- Operator-keyed `CanonicalTCSRecord`s produced when data rows exist.

**Adapter robustness (all):** wrong-GSTIN file ⇒ rejected/warned (FR-4); malformed file ⇒ job fails with actionable reason, prior data intact (FR-10, NFR-7); re-upload supersedes prior dataset (`is_current`).

## 6. GST calculation tests

Operate on `CanonicalTransaction[]` → section aggregates; assert against the golden figures.

**Section 4A (B2B), from Amazon B2B:**
- 2 invoices, invoice-wise; taxable ₹569.52; IGST ₹28.48; invoice value ₹598.00. Each invoice's POS = buyer GSTIN state; `inv_typ = R`, `rchrg = N`.

**Section 7 (B2CS), aggregation by POS + rate:**
- 30 aggregated rows; taxable ₹46,119.05; IGST ₹2,062.51; CGST ₹121.73; SGST ₹121.73; invoice value ₹48,425.00.
- Exactly one INTRA row (POS `27`, carrying CGST+SGST = ₹121.73 each) and 29 INTER rows (carrying IGST) — matches the JSON `b2cs` shape.
- B2C credit notes (Amazon refund, Flipkart returns, Meesho returns) are **netted in**, not separate.

**Section 12 (HSN):**
- HSN(B2B): 1 row, HSN `6505`, UQC PCS, qty 2, taxable ₹569.52, IGST ₹28.48 — equals 4A total.
- HSN(B2C): populated per the decided rule *(open)*.

**Section 13 (documents issued) — series & cancellation logic:**
- Invoices: `hdkml271`–`hdkml27235` (193), `IN-1`–`IN-26` (**totnum 24**, because cancelled invoice numbers in range are excluded — e.g. `IN-23` Cancel), `LWAEU4B270000001`–`…033` (33).
- Credit notes: `hdkml27C1`–`C60` (47), `hdkml27CM1`–`CM16` (16), `CN-1` (1), `MFAEOH3270000001`–`…011` (11), `LYAEFC6270000001`–`…004` (4).
- Asserts the builder reproduces these exact ranges/counts, including the IN-range gap.

**Section 14 (ECO u/s 52):**
- Meesho `27AARCM9332R1CO`: net ₹34,664.77 (IGST 1,598.67 / CGST 67.29 / SGST 67.29).
- Amazon `27AAICA3918J1CT`: net ₹6,625.67 (= B2B 569.52 + B2C 6,056.15) (IGST 274.37 / CGST 28.48 / SGST 28.48).
- Flipkart `27AACCF0683K1CS`: net ₹5,398.13 (IGST 217.95 / CGST 25.96 / SGST 25.96).

**Reconciliation invariants (cross-cutting, must pass on every run):**
1. B2CS taxable (₹46,119.05) = Meesho 34,664.77 + Amazon B2C 6,056.15 + Flipkart 5,398.13.
2. HSN(B2B) taxable = 4A taxable = ₹569.52.
3. Σ section-14 net = total operator-routed supplies (B2B + B2C).
4. `docs_13` net_issued counts = distinct documents across 4A/7/9B.
5. `totals` = section-wise sums; identical to what every renderer emits.

## 7. Export validation tests

**JSON export (vs `output_data/…json`):**
- **Schema validation** against the target GSTN schema (`version: GST3.1.6`).
- **Semantic golden-equality** — compare to the golden JSON ignoring key order and with arrays sorted by a canonical key; assert structures `b2b`, `b2cs` (30), `hsn.hsn_b2b`, `supeco.clttx` (3), `doc_issue` match field-for-field (e.g. `b2b[0].ctin = 29AADFA1246R1Z4`, `itms[0].itm_det.txval = 284.76`, `rt = 5`, `iamt = 14.24`).
- **Encoding** — `fp = 052026`, dates DD-MM-YYYY, `rchrg = N`, `inv_typ = R`, INTER rows have `iamt`, INTRA rows have `camt`+`samt`.
- **Round-trip** — re-parsing the exported JSON reproduces the same `CanonicalComputedReturn`.

**Excel export (vs `output_data/…xlsx`):**
- **Sheet set** exactly: `b2b,sez,de`, `b2cl`, `b2cs`, `cdnr`, `hsn(b2b)`, `hsn(b2c)`, `exemp`, `eco`, `docs`.
- **Header rows** match the GST offline-utility template per sheet (summary block + column headers).
- **Cell-level** comparison on data ranges: B2CS sheet has the 30 rows; `eco` sheet has the 3 operators with the values above; `docs` sheet reproduces the series ranges and the `Total Cancelled` count.
- **Filename** = `GSTR1_27ABGFB5693P1ZN_monthly_052026.xlsx` (RPT-4).

**Cross-format consistency (RPT-8):** on-screen totals == Excel totals == JSON totals == `CanonicalComputedReturn.totals`. A single test asserts all three renderers agree, since all derive from one computed object ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)).

## 8. Golden master tests (end-to-end)

The top of the pyramid and the literal statement of the goal.

- **Full-month run:** feed all seven sample files → generate → assert the produced JSON is semantically equal to `GSTR1_returns_…json` **and** the produced Excel is cell-equal to `GSTR1_…xlsx`. This single test is the contract "generated outputs always match expected outputs."
- **Per-section golden slices:** smaller goldens for 4A, 7, 12, 13, 14 so a failure localises quickly.
- **Idempotency:** running twice yields byte-identical canonical output and identical `result_hash`.
- **Order-independence:** uploading platforms in a different order yields the same computed return.
- **Regression gate:** the full golden test runs in CI on every change; a diff fails the build and prints the offending section/field. Updating a golden requires the explicit reviewed change described in §3.

## 9. Edge cases drawn from the real data (must each have a test)

- Cancelled invoice **number** inside an otherwise-continuous series (`IN-23`) → excluded from value, handled in series counts (IN range totnum 24, not 26).
- Refund that reverses a prior invoice (`IN-8`→`CN-1`, negative) nets correctly in B2CS and section 14.
- Same delivery state appearing as both intra (POS 27) and inter across rows → correct split per row.
- Unrounded float taxable values (Meesho `241.9047619…`) → consistent rounding; aggregate equals golden.
- Flipkart Cash Back credit notes causing the **+₹50.49** gap between Sales-Report sum (₹5,347.64) and reported ₹5,398.13 → handled per the SME-decided rule *(open — pin with golden once decided)*.
- Meesho suborder with no matching invoice number → reported as unmatched, not dropped.
- Header-only GST Portal TCS file → zero reconciliation rows, no error.
- UTGST / union-territory POS (columns exist in Amazon/Flipkart) → correct handling once a UT row appears.

## 10. Tolerances, determinism, and CI gating

- **Money:** exact to 2 dp after the rounding policy; the only epsilon is for the VP-6 "split ≈ taxable × rate" *check*, set to the rounding granularity.
- **Note on totals:** the per-platform sum is ₹46,119.06 vs the reported ₹46,119.05 — a 1-paisa artefact of per-row rounding; the test encodes the **golden** value and the documented rounding order, not a loose tolerance.
- **Determinism:** fixed sort keys for arrays; no wall-clock or locale in computation; `generated_at` excluded from golden comparison.
- **CI gates (block merge):** all unit + adapter + calculation + export + full golden master must pass; schema validation must pass; coverage of the calculation and adapter modules held above an agreed threshold.

## 11. Coverage / traceability matrix

| Area | Requirement(s) | Test level(s) |
|---|---|---|
| Classification, POS, tax split | FR-11/12/13/14, REG-3 | Unit, Calculation |
| Returns/refunds/cancellations netting | FR-15/16 | Unit, Adapter, Calculation |
| Per-platform parsing | FR-5/6/8/9, NFR-6 | Adapter |
| Section 4A/7/12/13/14 | FR-25/26/27 | Calculation, Golden |
| Excel + JSON exports | RPT-2/3/4, REG-2 | Export validation, Golden |
| Cross-format consistency | RPT-8, NFR-2/3 | Export, Golden |
| Upload summaries | FR-7, RPT-5/6 | Adapter |
| TCS reconciliation | FR-29/30/31, RPT-7 | Adapter, Calculation *(rules open)* |
| Edit/reclassify integrity & audit | FR-22/24, SEC-4 | Unit, Calculation |
| Open domain rules (B2CL, CDNR, HSN-B2C, TCS tolerance) | FR-28/31 (C) | Pinned by golden **after** SME decision |

**Bottom line:** the full golden-master E2E test (§8) is the guardian of the stated goal. Everything below it exists so that when that test fails, the failure is localised to a single function, adapter, calculation, or rendered field — and so that the expected outputs can only ever change on purpose.
