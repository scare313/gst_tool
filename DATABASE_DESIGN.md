# Database Design — GST SaaS

> Derived from [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) and its sources, especially [ADR-0004](docs/adr/0004-single-transactional-relational-store.md) (single transactional store), [ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md) (logical multi-tenancy), [ADR-0007](docs/adr/0007-object-storage-for-raw-uploads.md) (object storage), and [ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md) (single computation path).
> **Conceptual / logical design only — no SQL, no DDL, no engine-specific syntax.** Field "types" are generic (text, uuid, integer, decimal, timestamp, boolean, enum, json) and indicate intent, not a physical schema.

## Design tenets (carried from the ADRs)
1. **One transactional store** is the system of record for tenant, return, and normalised data; raw files live in **object storage** and are only *referenced* here.
2. **Every tenant-owned row carries `tenant_id`**; isolation is enforced centrally, never per query.
3. **Imported data and computed output are separate.** `line_item` is the editable source of truth after import; computed sections are *derived* and regenerated through the single computation path. Renderers (screen/Excel/JSON) never recompute.
4. **Auditable by construction** — edits to financial data are recorded in an append-only log; closed-period data is immutable.
5. Generic identifiers are surrogate UUIDs; natural keys (GSTIN, period) are attributes, not primary keys.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    TENANT ||--o{ APP_USER : "has"
    TENANT ||--o{ GSTIN_REGISTRATION : "manages"
    TENANT ||--o{ AUDIT_LOG : "scopes"
    APP_USER }o--o{ GSTIN_REGISTRATION : "access (via USER_GSTIN_ACCESS)"

    GSTIN_REGISTRATION ||--o{ FILING : "files"
    FILING ||--o{ UPLOAD : "receives"
    UPLOAD ||--|| INGESTION_JOB : "processed by"
    UPLOAD }o--|| PLATFORM : "from"
    INGESTION_JOB ||--o| PLATFORM_DATASET : "produces"
    FILING ||--o{ PLATFORM_DATASET : "aggregates"
    PLATFORM_DATASET ||--o{ LINE_ITEM : "contains"
    FILING ||--o{ LINE_ITEM : "owns"

    LINE_ITEM }o--o| ECOMMERCE_OPERATOR : "sold via"
    LINE_ITEM }o--o| STATE_CODE : "POS"

    FILING ||--o| COMPUTED_RETURN : "has current"
    COMPUTED_RETURN ||--o{ COMPUTED_SECTION_ROW : "summarises"
    COMPUTED_RETURN ||--o{ EXPORT_ARTIFACT : "rendered as"
    COMPUTED_RETURN ||--o{ DOCUMENT_SERIES : "section 13"

    FILING ||--o{ TCS_PORTAL_LINE : "compared with"
    FILING ||--o{ TCS_RECONCILIATION : "result"
    TCS_RECONCILIATION }o--|| ECOMMERCE_OPERATOR : "per operator"

    APP_USER ||--o{ AUDIT_LOG : "acts"
    LINE_ITEM ||--o{ AUDIT_LOG : "audited (polymorphic)"
```

*Cardinality legend:* `||` one, `o{` zero-or-many, `o|` zero-or-one, `}o--o{` many-to-many (resolved by a join entity).

---

## 2. Table definitions (logical)

Every tenant-owned table includes `tenant_id`, `created_at`, `updated_at`. Closed-period rows become read-only (see §6).

### 2.1 Identity & tenancy

**TENANT** — a customer account (a single seller, or an accountant firm managing many sellers).
- `tenant_id` (uuid, pk)
- `name` (text)
- `type` (enum: seller, accountant_firm)
- `plan` / `billing_ref` (text)
- `status` (enum: active, suspended, closed)
- `data_region` (text — India, per ADR-0006)

**APP_USER** — a person who signs in.
- `user_id` (uuid, pk) · `tenant_id` (fk)
- `email` (text, unique within tenant) · `display_name` (text)
- `role` (enum: owner, preparer, viewer)
- `status` (enum: invited, active, disabled) · `last_login_at` (timestamp)

**GSTIN_REGISTRATION** — a GSTIN the tenant prepares returns for.
- `gstin_registration_id` (uuid, pk) · `tenant_id` (fk)
- `gstin` (text, 15-char) · `state_code` (text, 2-digit, derived from gstin)
- `legal_name` · `trade_name` (text)
- `default_filing_type` (enum: monthly, quarterly) · `status` (enum: active, cancelled)

**USER_GSTIN_ACCESS** — which users may act on which GSTINs (needed for accountant firms; SCL-3).
- `tenant_id` (fk) · `user_id` (fk) · `gstin_registration_id` (fk)
- `access_level` (enum: manage, view) — composite key on the three ids.

### 2.2 Return lifecycle & ingestion

**FILING** — one GSTR-1 preparation for a GSTIN + period. The central aggregate.
- `filing_id` (uuid, pk) · `tenant_id` (fk) · `gstin_registration_id` (fk)
- `period_code` (text, MMYYYY) · `financial_year` (text, e.g. 2026-27)
- `filing_type` (enum: monthly, quarterly)
- `status` (enum: draft, importing, generated, exported, filed, locked)
- Unique per (`gstin_registration_id`, `period_code`, `filing_type`).

**PLATFORM** — reference list of supported marketplaces/sources.
- `platform_code` (enum/pk: meesho, amazon_b2b, amazon_b2c, flipkart, gst_portal_tcs)
- `display_name` (text) · `expected_files` (text)

**UPLOAD** — a raw file the user submitted; the file itself is in object storage.
- `upload_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk) · `platform_code` (fk)
- `original_filename` (text) · `object_storage_key` (text) · `content_hash` (text)
- `byte_size` (integer) · `uploaded_by` (fk → app_user) · `uploaded_at` (timestamp)
- `status` (enum: stored, queued, processed, failed, superseded)

**INGESTION_JOB** — the async worker job that parses an upload (ADR-0003).
- `job_id` (uuid, pk) · `tenant_id` (fk) · `upload_id` (fk, 1:1)
- `status` (enum: queued, running, succeeded, failed)
- `records_total` · `records_succeeded` · `records_rejected` (integer)
- `error_summary` (json — per-row reasons) · `started_at` · `finished_at` (timestamp)

**PLATFORM_DATASET** — the parsed, normalised result of one platform within a filing; holds the confirmation summary (RPT-5).
- `dataset_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk) · `platform_code` (fk) · `upload_id` (fk)
- `success_records` (integer) · `net_or_taxable_sale` (decimal)
- `b2b_sales` · `b2c_sales` · `cdnr` · `nil_rated` · `hsn_total` (decimal — per-platform summary, RPT-6)
- `is_current` (boolean — true for the active version; re-uploads supersede)

### 2.3 Transaction data (editable source of truth)

**LINE_ITEM** — one canonical normalised transaction line (sale, return, refund/credit note, cancellation). This is what Manage Data edits (FR-20/21).
- `line_item_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk) · `dataset_id` (fk) · `platform_code` (fk)
- `doc_type` (enum: invoice, credit_note) · `transaction_type` (enum: sale, return, refund, cancel)
- `invoice_no` (text) · `invoice_date` (date) · `credit_note_no` (text, nullable) · `credit_note_date` (date, nullable)
- `buyer_gstin` (text, nullable — presence drives B2B vs B2C) · `buyer_name` (text, nullable)
- `pos_state_code` (text, fk → state_code) · `supply_type` (enum: intra, inter)
- `hsn_code` (text) · `uqc` (text) · `quantity` (decimal)
- `taxable_value` · `igst` · `cgst` · `sgst` · `cess` (decimal)
- `tcs_igst` · `tcs_cgst` · `tcs_sgst` (decimal)
- `ecommerce_operator_id` (fk, nullable) · `rate` (decimal — e.g. 5.00)
- `source_reference` (text — order/suborder/shipment id back to the raw file)
- `is_manually_edited` (boolean) · `is_excluded` (boolean — e.g. cancellations)

### 2.4 Reference data (shared, not tenant-scoped)

**STATE_CODE** — POS mapping (FR-14).
- `state_code` (text, pk, 2-digit) · `state_name` (text) · `is_union_territory` (boolean — UTGST handling)

**ECOMMERCE_OPERATOR** — known operators (section 14).
- `operator_id` (uuid, pk) · `gstin` (text) · `name` (text) · `platform_code` (text)
- (e.g. Meesho 27AARCM9332R1CO, Amazon 27AAICA3918J1CT, Flipkart 27AACCF0683K1CS).

### 2.5 Computed output (derived; single computation path — ADR-0009)

**COMPUTED_RETURN** — an immutable snapshot of the computed GSTR-1 for a filing version.
- `computed_return_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk)
- `schema_version` (text — e.g. GST3.1.6) · `rounding_policy` (text)
- `generated_at` (timestamp) · `generated_by` (fk) · `is_current` (boolean)
- `totals` (json — headline reconciling figures) · `result_hash` (text)

**COMPUTED_SECTION_ROW** — the aggregated rows per GSTR-1 section that renderers read.
- `row_id` (uuid, pk) · `tenant_id` (fk) · `computed_return_id` (fk)
- `section` (enum: b2b_4a, b2cl_5, b2cs_7, exempt_8, cdnr_9b, hsn_b2b_12, hsn_b2c_12, eco_14)
- `pos_state_code` (text, nullable) · `rate` (decimal, nullable) · `supply_type` (enum: intra, inter, nullable)
- `recipient_gstin` / `operator_gstin` (text, nullable)
- `record_count` (integer) · `taxable_value` · `igst` · `cgst` · `sgst` · `cess` · `invoice_value` (decimal)

**DOCUMENT_SERIES** — section 13 (documents issued).
- `series_id` (uuid, pk) · `tenant_id` (fk) · `computed_return_id` (fk)
- `nature` (enum: invoice, credit_note) · `serial_from` · `serial_to` (text)
- `total_number` · `cancelled` · `net_issued` (integer)

**EXPORT_ARTIFACT** — a generated downloadable file (RPT-2/3/4); stored in object storage.
- `artifact_id` (uuid, pk) · `tenant_id` (fk) · `computed_return_id` (fk)
- `format` (enum: excel, json) · `object_storage_key` (text) · `filename` (text)
- `schema_version` (text) · `content_hash` (text) · `generated_at` (timestamp)

### 2.6 TCS reconciliation

**TCS_PORTAL_LINE** — rows parsed from the uploaded GST Portal TCS report (FR-29).
- `portal_line_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk)
- `operator_gstin` (text) · `gross_value` · `supplies_returned` · `net_value` (decimal)
- `igst` · `cgst` · `sgst` (decimal) · `pos_state_code` (text) · `source_upload_id` (fk)

**TCS_RECONCILIATION** — per-operator comparison result (FR-30/31, RPT-7).
- `reconciliation_id` (uuid, pk) · `tenant_id` (fk) · `filing_id` (fk) · `operator_id` (fk)
- `platform_net_value` · `portal_net_value` · `difference` (decimal)
- `status` (enum: matched, within_tolerance, mismatch) · `tolerance_applied` (decimal) · `remarks` (text)

### 2.7 Audit

**AUDIT_LOG** — append-only record of significant actions (SEC-4).
- `audit_id` (uuid, pk) · `tenant_id` (fk) · `actor_user_id` (fk, nullable for system)
- `entity_type` (text — e.g. line_item, filing, upload) · `entity_id` (uuid)
- `action` (enum: create, update, delete, reclassify, generate, export, file)
- `before` (json, nullable) · `after` (json, nullable) · `occurred_at` (timestamp)
- Insert-only; no updates or deletes permitted.

---

## 3. Relationships (summary)

- **TENANT** is the root of every ownership chain; it has many **APP_USER**, many **GSTIN_REGISTRATION**, and scopes all **AUDIT_LOG** rows.
- **APP_USER ↔ GSTIN_REGISTRATION** is many-to-many via **USER_GSTIN_ACCESS** (an accountant firm's preparers each access a subset of client GSTINs).
- **GSTIN_REGISTRATION → FILING** one-to-many (one filing per period/frequency).
- **FILING** is the aggregate root for a return: it has many **UPLOAD**s (each with one **INGESTION_JOB**), many **PLATFORM_DATASET**s, and many **LINE_ITEM**s.
- **PLATFORM_DATASET → LINE_ITEM** one-to-many; line items also reference the filing directly for query convenience and isolation.
- **LINE_ITEM** optionally references **ECOMMERCE_OPERATOR** and **STATE_CODE** (reference data, not tenant-scoped).
- **FILING → COMPUTED_RETURN** one-to-(zero-or-one current, many historical versions). A **COMPUTED_RETURN** has many **COMPUTED_SECTION_ROW**s and **DOCUMENT_SERIES**, and is rendered into many **EXPORT_ARTIFACT**s.
- **FILING** has many **TCS_PORTAL_LINE**s and **TCS_RECONCILIATION** rows; each reconciliation row is per **ECOMMERCE_OPERATOR**.
- **AUDIT_LOG** references entities polymorphically (`entity_type` + `entity_id`) rather than by hard foreign keys, so it can record any change.

---

## 4. Audit model

- **Append-only audit log.** Every create/update/delete/reclassify/generate/export/file action on tenant-owned financial data writes one immutable `AUDIT_LOG` row with actor, entity, timestamp, and `before`/`after` snapshots. The log is never updated or deleted.
- **Edit provenance on line items.** `LINE_ITEM.is_manually_edited` flags user-changed rows so imported vs corrected data is always distinguishable (NFR-4); the full change history lives in `AUDIT_LOG`.
- **Reclassification is a first-class audited action.** Removing a buyer GSTIN (B2B → B2C) records a `reclassify` entry capturing the prior GSTIN — needed because it changes which section reports the invoice.
- **Computed returns are versioned, not mutated.** Each generation creates a new immutable `COMPUTED_RETURN` (with `result_hash`); the prior version is retained, so any exported/filed figure can be reproduced exactly.
- **Export and filing events** are logged with the artifact hash, giving an end-to-end trail from raw upload → line items → computed return → exported file.
- **Closed-period immutability.** Once a `FILING` reaches `locked`/`filed`, its line items and computed returns become read-only; further changes require an explicit amendment flow (future scope).

---

## 5. Tenant isolation model (ADR-0005)

- **Mandatory tenant key.** Every tenant-owned row carries `tenant_id`. Reference tables (`STATE_CODE`, `ECOMMERCE_OPERATOR`, `PLATFORM`) are global and read-only.
- **Central enforcement, not per query.** A single tenant-context boundary wraps every request and every background job; data access is filtered by the active `tenant_id` in one place, so no code path can accidentally omit it. This is the single most important control — tenant leakage is the highest-severity product risk.
- **Two-level scoping for accountant firms.** The tenant is the firm; `USER_GSTIN_ACCESS` further restricts which GSTINs a given user may see, so one preparer cannot view another client's GSTIN even within the same tenant.
- **Object-storage isolation.** Raw files and export artifacts are stored under tenant-partitioned key prefixes and accessed only through tenant-scoped, time-limited references — the storage key alone is never a capability.
- **Escalation path.** Launch uses logical (row-level) isolation. Specific high-sensitivity or enterprise tenants can be escalated to **schema-per-tenant** or **database-per-tenant** later without changing the application model (ADR-0005 revisit trigger).
- **Verification.** Cross-tenant access attempts are covered by automated isolation tests and an external review before GA (Sprint 6).

---

## 6. Storage strategy

Two stores with a clear division of responsibility (ADR-0004, ADR-0007):

| Data | Store | Rationale |
|---|---|---|
| Tenant, user, GSTIN, filing, line items, computed sections, reconciliation, audit | **Transactional relational store** (India region) | Strong consistency, transactions, constraints — totals reconcile by construction; centralised audit and isolation |
| Raw uploaded files; generated Excel/JSON artifacts | **Object storage** (India region) | Large binaries don't belong in the transactional DB; durable, cheap; supports re-processing and audit; retention controls |

- **Separation of raw vs normalised.** The relational store holds only an `object_storage_key` + `content_hash` reference to each raw file; the file is re-readable by workers for re-processing and remains the audit source.
- **Computed output is reproducible.** `COMPUTED_RETURN` snapshots plus stored `EXPORT_ARTIFACT` hashes mean a filed return can always be re-derived and verified.
- **Retention & disposal.** Closed-period raw files and artifacts are governed by a retention policy (SEC-7); the transactional records and audit log are retained for the statutory period. Disposal is policy-driven on object storage, where the bulk of data sits.
- **Money fields** use fixed-precision decimals (never floating point) under the one documented rounding policy (NFR-3) so screen, Excel, and JSON agree.

---

## 7. Future scaling strategy

Aligned with the bursty, filing-deadline-driven workload and the ADR revisit triggers.

- **Partitioning by period (and tenant).** `LINE_ITEM`, `COMPUTED_SECTION_ROW`, `AUDIT_LOG`, and `TCS_*` grow per filing period; partition by `period_code` (and/or `tenant_id`) so hot current-period data stays small and closed periods can be archived cheaply.
- **Archive closed periods.** Once `filed`/`locked`, a filing's heavy detail can move to cold/archival storage, keeping the operational dataset bounded regardless of history depth.
- **Read replicas for read-heavy peaks.** Report/review screens at filing deadlines are read-dominated; route them to replicas while writes (ingestion, edits) stay on the primary.
- **Independent worker scaling.** Ingestion volume scales on the worker tier, not the database; the queue absorbs deadline spikes (ADR-0003).
- **Tenant isolation escalation.** Large/sensitive tenants move to schema- or database-per-tenant as a contained change (ADR-0005), which also distributes load off a single shared store.
- **Service extraction.** If ingestion or computation outgrows the monolith, those modules (and potentially their data) split into services (ADR-0002 / ADR-0004 revisit triggers); the canonical models in §2.3 and §2.5 are the contract that makes this clean.
- **Reference-data caching.** `STATE_CODE` and `ECOMMERCE_OPERATOR` are small, global, and cacheable, removing them from hot query paths.
- **Headroom for new scope.** The schema generalises to multiple tax rates, multiple HSN codes, UT/UTGST, additional platforms, and quarterly/IFF periods without structural change (SCL-5/6) — new sections add `COMPUTED_SECTION_ROW.section` enum values, new platforms add `PLATFORM`/adapter rows.
