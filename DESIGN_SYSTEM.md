# Design System — GST SaaS

> Part 1 analyses the UI principles behind **Zerodha** (Kite, Console, Coin).
> Part 2 translates them into a concrete design system for the GST tool described in [REQUIREMENTS.md](REQUIREMENTS.md) and [ARCHITECTURE.md](ARCHITECTURE.md).
> This is a design specification — no code.

---

# Part 1 — Zerodha UI principles

Zerodha's products (Kite for trading, Console for reports/back-office, Coin for mutual funds) are widely regarded as the cleanest financial UIs in India. The principles below are the ones worth borrowing for a tax/finance SaaS.

### 1.1 Information density
- **High density, low noise.** Zerodha shows a lot of numbers per screen (watchlists, holdings, order books, P&L) but keeps each row quiet: thin rows, tight type, minimal borders, generous use of whitespace *between* groups rather than within them.
- **Numbers are the hero.** Tabular numerals, right-aligned figures, consistent decimal places. The UI never lets decoration compete with data.
- **Progressive disclosure.** Summary first, detail on demand — a holding expands to show breakdown; an order row opens into full detail. The default view is scannable; depth is one click away.
- **Restraint with chrome.** Few heavy containers; data sits on a near-flat surface separated by hairline dividers, not boxes-within-boxes.

### 1.2 Dashboard layout
- **Summary band on top, detail below.** Console opens with a few headline figures (P&L, holdings value), then drills into tables and charts. The eye lands on the aggregate before the rows.
- **Predictable grid.** Consistent column rhythm and alignment across screens; a user who learns one table can read them all.
- **One primary object per screen.** Each screen answers one question (today's positions, this statement, this fund) rather than cramming several.
- **Charts are supporting, not decorative.** Used where a trend matters; otherwise tables win.

### 1.3 Navigation
- **Flat and persistent.** A small, stable top-level menu (Kite: Dashboard, Orders, Holdings, Positions, Funds). Little nesting; the user is rarely more than two levels deep.
- **Keyboard-first power use.** Kite supports search-and-shortcuts (instant instrument search, hotkeys) for frequent actions — speed for repeat users.
- **Context stays put.** Navigating doesn't dump the user; the active section is always obvious.

### 1.4 Color usage
- **Mostly neutral.** A near-monochrome canvas (white/very light grey, dark text) so color *means* something when it appears.
- **Semantic, not decorative color.** A single brand accent (Zerodha's blue) for interactive elements; **green = gain/positive, red = loss/negative** used sparingly and only for their meaning.
- **Color is never the only signal.** Sign, arrows, and labels accompany red/green so meaning survives color-blindness and grayscale.

### 1.5 Accessibility
- **Strong text contrast** against light backgrounds; legible at small sizes thanks to a clean sans and tabular figures.
- **Redundant encoding** of状态 (status) — text + sign + color, not color alone.
- *Caveat:* dense financial UIs trade some comfort (small targets, tight rows) for density; a tax product serving less-expert users should soften this (see Part 2).

### 1.6 Mobile responsiveness
- **Purpose-built mobile, not a shrunk desktop.** The Kite mobile app reflows to single-column, prioritises the most-used actions, and uses bottom navigation for thumb reach.
- **Same data model, different layout.** Tables become stacked cards on small screens; the headline summary stays on top.

### Net takeaways to carry forward
1. Let data be the design; keep chrome minimal.
2. Summary-first, detail-on-demand.
3. Flat navigation + keyboard speed for repeat work.
4. Neutral canvas; color only for meaning, never as the sole signal.
5. Mobile is a re-layout, not an afterthought.

---

# Part 2 — Design system for the GST SaaS

The GST tool is used by sellers and accountants doing **repetitive, deadline-driven, number-heavy** work (upload reports, reconcile, review invoices, file). That maps almost exactly onto Zerodha's strengths — with one adjustment: our users are **less expert and more error-averse** than active traders, so we keep the density but raise comfort, guidance, and error-prevention.

## 2.1 Design principles (the rules)
1. **Numbers first.** Tabular figures, right-aligned, fixed decimals (₹), consistent across screen, Excel, and JSON renderers (mirrors NFR-3/RPT-8).
2. **Summary-first, detail-on-demand.** Every screen leads with reconciling totals, then rows; section-level summaries expand to invoice level (mirrors the GSTR-1 section structure).
3. **Quiet canvas, meaningful color.** Neutral surface; one brand accent; semantic green/amber/red reserved for reconciliation/validation status — always paired with an icon and label.
4. **Trust through transparency.** Show counts, what was netted/excluded/reclassified, and why (NFR-5). Never make a financial figure appear without a traceable source.
5. **Prevent errors, then surface them.** Validate on upload; make destructive actions (delete dataset, remove buyer GSTIN) explicit and reversible where possible (SEC-4 audit trail).
6. **Flat navigation, keyboard-friendly.** Repeat users (accountants filing many GSTINs) get fast tenant/period switching and shortcuts.
7. **Responsive by re-layout.** Tables → stacked cards on mobile; summary always on top.

## 2.2 Color tokens
A neutral base with a calm, trustworthy accent (deep teal/indigo reads "finance" without copying Zerodha's blue). Semantic colors are for status only.

| Token | Light value (hint) | Use |
|---|---|---|
| `--bg` | #FFFFFF / #FAFBFC | App canvas |
| `--surface` | #FFFFFF | Cards, tables |
| `--surface-alt` | #F4F6F8 | Zebra rows, summary bands |
| `--border` | #E3E8EE | Hairline dividers (1px) |
| `--text-primary` | #1A2027 | Figures, headings |
| `--text-secondary` | #5B6770 | Labels, captions |
| `--text-muted` | #8A949E | Hints, placeholders |
| `--accent` | #0F6E6E (teal) | Primary actions, links, active nav |
| `--accent-weak` | #E6F2F2 | Selected/hover backgrounds |
| `--success` | #1E7E45 | Reconciled / matched / positive |
| `--warning` | #B26A00 | Needs review / mismatch within tolerance |
| `--danger` | #C0392B | Error / failed upload / negative |
| `--info` | #2C5DAA | Neutral notices |

Rules: semantic colors **never** stand alone — pair with icon + text. Define a dark-theme mapping of the same tokens (power users / long sessions). Maintain ≥ 4.5:1 contrast for body text, ≥ 3:1 for large text and UI borders.

## 2.3 Typography
- **Sans-serif UI face** (e.g. Inter / system sans) with a **tabular-figures** variant enabled for all numeric columns.
- Scale (rem): `12` caption · `14` body/table · `16` base · `20` section title · `24` page title · `30` headline metric. Line-height 1.4–1.5 for text, 1.2 for dense tables.
- Weight: 400 body, 500 labels/headers, 600 totals and page titles. Numbers right-aligned; currency symbol and decimals consistent.

## 2.4 Spacing & layout grid
- **4px base unit**; spacing scale 4/8/12/16/24/32/48.
- 12-column responsive grid, max content width ~1280px; comfortable gutters.
- Density follows Zerodha-but-softer: table row height **40px** (vs trading's ~32px) for less-expert users; compact mode (32px) available for power users.
- Whitespace lives **between groups**, not inside rows.

## 2.5 Navigation
- **Persistent left rail** (collapsible) with flat top-level items mapped to the workflow:
  `Dashboard · Import · GSTR-1 · Manage Data · TCS Reconciliation · Filings · Settings`.
- **Top bar:** tenant (GSTIN) switcher + return-period selector (month/quarter, year) — always visible because they scope everything (FR-3). A global command/search (⌘K) for jump-to-section and jump-to-invoice.
- **Breadcrumbs** within deep views (e.g. GSTR-1 › Section 7 › invoice). Never more than two levels of nesting.
- Active section and current tenant/period must be unmistakable at all times.

## 2.6 Core components
- **Metric card** — large tabular figure + label + status chip (e.g. "B2CS Taxable ₹46,119.05 · Reconciled"). Used in the summary band.
- **Data table** — right-aligned numerics, zebra rows, hairline dividers, sticky header + sticky totals row, column sort, inline edit affordance (pencil) per the Manage Data grids (FR-20/21), row-expand for detail.
- **Status chip** — success/warning/danger/info; icon + text + color.
- **Upload dropzone** — per-platform tiles (Meesho / Amazon B2B / Amazon B2C / Flipkart / GST Portal) showing accepted/expected files, async progress, and a completion summary card (Success Records + Net/Taxable Sale) per RPT-5.
- **Section panel** — GSTR-1 section with summary header (count, taxable, IGST/CGST/SGST, invoice value) that expands to its table; one panel per section (4A, 5, 7, 9B, 12, 8, 13, 14).
- **Reconciliation view** — side-by-side platform-TCS vs GST-Portal-TCS per operator, with match/mismatch chips and a tolerance note (RPT-7).
- **Confirmation dialog** — required for delete/reclassify; states the consequence ("Removing GSTIN reclassifies this invoice as B2C").
- **Export menu** — Excel / JSON, with filename preview encoding GSTIN + frequency + period (RPT-4).
- **Empty / error / loading states** — explicit for every async surface (async ingestion, ADR-0003): skeleton tables while jobs run, actionable error cards on parse failure (FR-10).

## 2.7 Data-display rules (finance-specific)
- Currency: ₹ prefix, thousands separators (Indian grouping, e.g. 46,119.05), always 2 decimals in displayed totals.
- Negative values (returns/credit notes): red text **with** a minus sign and optional parentheses — never color alone.
- GSTINs shown in monospace-ish tabular style; POS shown as code + state name on hover.
- Every computed total carries a tooltip/link to its source (reconciliation transparency).

## 2.8 Accessibility (commitments)
- Target **WCAG 2.1 AA**: contrast ratios above; visible keyboard focus rings; full keyboard operability of tables, dropzones, and dialogs.
- **No information by color alone** — sign + icon + label accompany all semantic color.
- Hit targets ≥ 40px on touch; labels on all inputs; ARIA roles on tables/status; respect reduced-motion.
- Localisation-ready (English first; Indian-language expansion later) and tolerant of long translated labels.

## 2.9 Mobile responsiveness
- **Re-layout, not shrink.** ≥1024px: rail + multi-column tables. 768–1024px: collapsed rail, single primary table. <768px: bottom tab bar (Dashboard · Import · GSTR-1 · Reconcile · More), tables become **stacked cards** (label–value pairs), summary band stays pinned on top.
- Uploads supported on mobile but optimised for review/approval on the go; heavy multi-file import is desktop-primary.
- Tenant/period selector moves into a top sheet on small screens.

## 2.10 What we deliberately do *differently* from Zerodha
- **Softer density and more guidance** — our users file occasionally and fear mistakes, so we add inline help, confirmations, and explanatory summaries that a trading UI omits.
- **Reconciliation/status color** (amber for "needs review") is a first-class part of our palette; trading UIs mostly need only gain/loss.
- **Audit visibility** — edits and their trail are surfaced in the UI (SEC-4), which a brokerage front-end doesn't expose.

---

## Traceability
Density/number-first → NFR-2, NFR-3, RPT-1/8. Upload UX → FR-5/7/10, RPT-5, ADR-0003. Manage Data grids → FR-20/21/22. Section panels → FR-25/27, RPT-1. Reconciliation → FR-29/30, RPT-7. Tenant/period scoping → FR-3, SCL-3. Accessibility → SEC-3 (PII care) and the accessibility requirements implied by a public SaaS. Export menu → RPT-2/3/4.
