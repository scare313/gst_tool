# Production Tech Stack — GST SaaS

> A concrete, opinionated recommendation for a **solo founder** launching an **India-resident, multi-tenant SaaS** with **heavy Excel processing**, optimised for **low cost now** and a **clear scaling path**.
> Aligned with the ADRs: modular monolith + workers ([ADR-0002](docs/adr/0002-modular-monolith-with-background-workers.md)), async ingestion ([ADR-0003](docs/adr/0003-asynchronous-queue-driven-ingestion.md)), single transactional store ([ADR-0004](docs/adr/0004-single-transactional-relational-store.md)), logical multi-tenancy ([ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md)), India residency ([ADR-0006](docs/adr/0006-india-data-residency.md)), object storage ([ADR-0007](docs/adr/0007-object-storage-for-raw-uploads.md)).

## The one decision that drives everything: Python backend

The hard part of this product is parsing fragile, multi-sheet Meesho/Amazon/Flipkart exports — including real files in `input_data/` with broken sheet-dimension metadata and ~85-column CSVs. **Python's `openpyxl` + `pandas` are the most mature tools for exactly this**, and they map cleanly onto the `CanonicalDataModel` via Pydantic. So the backend is Python; everything else is chosen to sit comfortably around it and stay in an India region.

## Recommended stack at a glance

| Layer | Primary pick | Why (one line) | Leaner/alt option |
|---|---|---|---|
| **Frontend** | React + TypeScript (Vite SPA), Tailwind, TanStack Query + TanStack Table | Dense data tables = the design system's core; static SPA has no residency concern | Next.js if SEO/marketing pages share the app |
| **Backend** | Python + **FastAPI** (modular monolith), Pydantic, pandas + openpyxl | Best Excel tooling; Pydantic = the canonical model; async API | Django if you want more batteries (admin/ORM) |
| **Database** | **PostgreSQL** (managed, Mumbai) — AWS RDS / Aurora Serverless v2 | Transactional correctness, decimals, JSONB, partitioning, RLS for tenancy | Supabase Postgres (bundles auth+storage) |
| **Queue** | **AWS SQS** (managed) + a worker process | No broker to run; long Excel jobs off the request path; solo-ops-friendly | Postgres-backed job table to start (zero extra infra) |
| **Storage** | **AWS S3** (ap-south-1) | Raw uploads + export artifacts; cheap, durable, in-region | Supabase Storage (if Supabase-centric) |
| **Auth** | **Amazon Cognito** (Mumbai) | In-region PII, hosted, multi-tenant via your own tenant model | Clerk/Supabase Auth (better DX; check residency) |
| **Payments** | **Razorpay** | India-first: UPI, cards, subscriptions, auto GST invoices | Stripe (add later for international) |
| **Hosting** | **AWS Mumbai (ap-south-1)** — ECS Fargate for web + worker containers | Everything genuinely in-region, one vendor, scales | Lightsail Containers (cheapest) → Fargate later |
| **Monitoring** | **Sentry** (errors) + CloudWatch (infra/logs) + BetterStack (uptime) | Generous free tiers; covers errors, metrics, alerts | Grafana Cloud free tier instead of BetterStack |

**Shape:** one AWS account in `ap-south-1`. A FastAPI container (web) and the same image run as a worker container, both on ECS Fargate; RDS Postgres; S3 buckets; SQS queue; Cognito; Razorpay via API; Sentry/CloudWatch for observability. A React SPA on S3+CloudFront (or Cloudflare Pages).

---

## Rationale by layer

### Frontend — React + TypeScript (Vite SPA)
- The product is **dense, number-heavy, interactive tables** (GSTR-1 sections, Manage Data grids). React + **TanStack Table** (virtualised, sortable) and **TanStack Query** (server-state, polling for async ingestion jobs) fit this exactly.
- **Tailwind** expresses the [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) tokens directly; tabular numerals, status chips, and the left-rail layout are trivial.
- A **static SPA has no data at rest**, so serving it from a CDN (S3+CloudFront or Cloudflare Pages) raises **no residency concern** while being effectively free.
- *Why not Next.js as primary:* SSR adds a server runtime the app doesn't need (it's an authenticated data tool, not a content site). Choose Next.js only if marketing pages live in the same app.

### Backend — Python + FastAPI (modular monolith)
- **Excel processing is the moat** → Python (`openpyxl` for fragile workbooks, `pandas` for transforms). No other ecosystem is as strong here.
- **FastAPI + Pydantic** make the `CanonicalDataModel` literally the type system: validation rules (VP-1…VP-7) become Pydantic validators; one computation path ([ADR-0009](docs/adr/0009-single-computation-path-and-versioned-exports.md)) is a module that renderers call.
- **Modular monolith** ([ADR-0002](docs/adr/0002-modular-monolith-with-background-workers.md)): one codebase, clean module seams (ingestion · computation · export · reconciliation · tenancy). The **same image runs as web and as worker** — minimal ops for a solo founder.
- `decimal.Decimal` everywhere for money (NFR-3) — no floating point.
- *Why not Node/Go:* worse Excel libraries; you'd fight the file formats. *Why not Django as primary:* FastAPI is lighter and its Pydantic-first design matches the canonical model; Django is a fine alternative if you value its admin/ORM.

### Database — Managed PostgreSQL (Mumbai)
- [ADR-0004](docs/adr/0004-single-transactional-relational-store.md) wants one transactional store; Postgres gives **transactions, constraints, `numeric` decimals, JSONB** (for computed-return snapshots and audit before/after), **table partitioning** (by period — the scaling plan), and **Row-Level Security** which directly reinforces tenant isolation ([ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md)).
- **RDS** (or **Aurora Serverless v2**, which scales down between filing peaks for cost) in `ap-south-1` keeps data in-region ([ADR-0006](docs/adr/0006-india-data-residency.md)).
- *Alternative:* **Supabase** (Postgres in Mumbai) is attractive for a solo founder because it bundles **Auth + Storage**, collapsing three vendors into one — at the cost of being slightly less in-control than raw AWS. A perfectly valid "go faster" choice.

### Queue — SQS (managed) + worker
- Async, queue-driven ingestion is mandated by [ADR-0003](docs/adr/0003-asynchronous-queue-driven-ingestion.md). **SQS is fully managed — nothing to run, patch, or scale** — which is exactly right for a solo founder, and it absorbs filing-deadline bursts.
- The worker container polls SQS, runs the heavy parse/compute, writes to Postgres/S3, updates job status (the SPA polls via TanStack Query).
- *Leaner start:* a **Postgres-backed job table** (claim-with-`SKIP LOCKED`) adds **zero extra infrastructure** and is fine at launch volume; move to SQS when worker concurrency grows. *Why not Redis+Celery:* Redis is one more stateful service to operate; SQS or a Postgres queue avoid it.

### Storage — S3 (ap-south-1)
- [ADR-0007](docs/adr/0007-object-storage-for-raw-uploads.md): raw uploads and generated Excel/JSON live in object storage, referenced from Postgres. **S3 in Mumbai** is cheap, durable, in-region, with lifecycle rules for the **retention/disposal** policy (SEC-7).
- Tenant-partitioned key prefixes + short-lived presigned URLs enforce isolation (the key is never a capability).
- *Alternative:* Supabase Storage if going Supabase-centric. (Avoid Cloudflare R2 here despite its low egress — residency control is weaker for GST data.)

### Auth — Amazon Cognito (Mumbai)
- A solo founder should **not build auth**. Cognito is **hosted, in-region**, supports email/social, MFA, and JWTs FastAPI can verify. Multi-tenancy is modelled in your own `tenant`/`user_gstin_access` tables (the [DATABASE_DESIGN.md](DATABASE_DESIGN.md) model), with Cognito just proving identity.
- *Alternatives:* **Clerk** has the best DX and built-in B2B "organizations" (a natural fit for accountant firms), and **Supabase Auth** keeps users in your Mumbai Postgres. Both are great — confirm where they store PII against your residency commitment before choosing over Cognito.

### Payments — Razorpay
- **India-first**: native **UPI**, cards, netbanking, **subscriptions/recurring**, and **automatic GST-compliant invoicing** — which a GST product's own customers will expect. Settlement to Indian bank accounts, INR-native.
- *Why not Stripe as primary:* Stripe's India domestic support and UPI/subscription story is weaker; add Stripe later only if you sell internationally.

### Hosting — AWS Mumbai (ap-south-1), ECS Fargate
- The decisive constraint is **genuine India residency for data + compute** ([ADR-0006](docs/adr/0006-india-data-residency.md)). AWS `ap-south-1` is the cleanest way to get **DB + compute + storage + queue + auth all in one in-region account**, avoiding cross-region latency on the hot ingestion path.
- **ECS Fargate** runs the web and worker containers without managing servers; scale the **worker count up at filing deadlines** and the **web tier on traffic** — independently, per [ADR-0002](docs/adr/0002-modular-monolith-with-background-workers.md).
- *Cheapest start:* **Lightsail Containers** (flat low monthly price) for the same two containers; graduate to Fargate/ECS when you need autoscaling. *Why not Render/Railway/Fly as primary:* none offer an India region today, which conflicts with the residency commitment for GST data.

### Monitoring — Sentry + CloudWatch + BetterStack
- **Sentry** for application errors/traces (free tier covers a solo launch) — essential for diagnosing parse failures across messy real-world files.
- **CloudWatch** for infra metrics, logs, and alarms (native to the AWS stack; queue depth, worker failures, RDS health).
- **BetterStack** (or Grafana Cloud free tier) for uptime checks and a public status page.
- This trio covers errors, metrics, and availability on **free/low tiers** while you're small.

---

## Cost efficiency (launch posture)
- **Scale-to-low, not scale-to-zero everywhere:** Aurora Serverless v2 (or a small RDS instance), Fargate with a minimal baseline + burst at deadlines, SQS (pay-per-message), S3 (pennies). Most months this is a **low double-digit USD** bill.
- **Free tiers do real work:** Sentry, BetterStack/Grafana, CloudFront/Cloudflare for the SPA.
- **Defer the broker:** start with a Postgres job table; adopt SQS when needed. One fewer service = less cost and less ops.
- **One language, one image:** Python for web + workers means a single build, single skill set — the scarcest resource (founder time) is conserved.

## Scaling path (when the time comes)
1. **Vertical first:** bump Fargate task size / Aurora capacity — absorbs early growth with zero code change.
2. **Independent worker scaling:** raise worker count / SQS consumers for filing-peak bursts (already designed for).
3. **Read replicas** for report-heavy deadline reads; **partition** `line_item`/`audit_log` by period and **archive** closed periods (per [DATABASE_DESIGN.md](DATABASE_DESIGN.md) §7).
4. **Service extraction:** peel **ingestion** and **computation** into their own services only when volume/team demands it ([ADR-0002](docs/adr/0002-modular-monolith-with-background-workers.md) / [ADR-0004](docs/adr/0004-single-transactional-relational-store.md) revisit triggers) — the canonical model is the contract that makes this clean.
5. **Tenant isolation escalation:** move large/sensitive tenants to schema- or DB-per-tenant ([ADR-0005](docs/adr/0005-logical-multi-tenancy-with-tenant-key.md)).
6. **Future AI** ([ADR-0010](docs/adr/0010-ai-as-advisory-isolated-consumers.md)): an isolated worker consuming the same queue/events, advisory-only — no change to the filing path.

## Honest trade-offs
- **AWS is more setup than a PaaS.** The price of genuine in-region residency + a clean scaling path is more initial config than Render/Railway. If launch speed trumps strict residency control, the **Supabase (Mumbai) + a Mumbai compute** variant is the faster solo-founder path and still in-region.
- **Cognito DX is mediocre.** If onboarding friction matters more than vendor consolidation, Clerk/Supabase Auth are nicer — just verify residency.
- **Cross-vendor variants add latency/egress.** Keep DB and compute in the same region/cloud; don't split the hot ingestion path across regions.
