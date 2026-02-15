# Part 3 — POC and Release

How to get from Part 1 + Part 2 design to a working POC and then to a solid production release. Blockers, estimates, who does what, and how we’d release.

---

## 1. When is the POC done?

- We’ve crawled **at least 1M URLs** from **3–5 domains** (e.g. amazon, walmart, bestbuy) for one month.
- Pipeline works: input (file or MySQL) → queue → workers → Part 1 → unified schema → storage.
- Workers fetch and respect robots.txt; crawl delay is configurable.
- Metadata (and optionally body preview) is in storage and queryable.
- We have basic metrics (throughput, errors, queue depth), one dashboard, and a couple of alerts (e.g. queue backing up, workers failing).
- No third-party “crawl this URL” services — only our Part 1 (or equivalent) code.

Out of scope for POC: full billions scale, multi-region, fancy cost tricks, formal external SLA.

---

## 2. Next steps (in order)

1. **Ingestion** — Batch reader for file and/or MySQL; push URL batches to a queue. Dedupe (e.g. Redis or DB). *Owner: Backend.*

2. **Queue + workers** — Worker that pulls messages, parses URL list, calls Part 1 for each URL. No rate limiting yet. *Owner: Backend.*

3. **Robots.txt** — Fetch, parse, cache per origin; in worker, check allowed/disallowed and crawl-delay before calling crawler. *Owner: Backend.*

4. **Per-domain rate limit** — Shared limiter (e.g. Redis), enforce delay per domain in workers. *Owner: Backend.*

5. **Storage + schema** — Finalize record format (Part 2), writer to BigQuery/Parquet/DynamoDB. Map Part 1 CrawlResult into it. *Owner: Backend or Data.*

6. **Config** — Global and per-domain (delay, timeout, blacklist) in file or parameter store. *Owner: Backend.*

7. **Retries + DLQ** — Retry with backoff; after N failures send to DLQ and log. *Owner: Backend.*

8. **Monitoring** — Instrument workers (throughput, latency, errors), expose to Prometheus/CloudWatch, one dashboard, 2–3 alerts. *Owner: Platform/DevOps.*

9. **POC run** — Ingest 1M URLs (3–5 domains, one month), run end-to-end, validate data and metrics. *Owner: Team.*

---

## 3. Blockers: known vs unknown, easy vs hard

| Blocker | Known? | Easy/Hard | What we do |
|---------|--------|-----------|------------|
| Robots.txt edge cases | Yes | Easy | Use a standard parser + a few real-world samples in tests. |
| Sites blocking/throttling | Yes | Hard | Respect robots and delay; blacklist where needed; accept some % failure; put it in the SLO. |
| MySQL read throughput | Yes | Medium | Batch reads, index by year_month; if it hurts, export to file and ingest from file. |
| Queue message size | Yes | Easy | Batch URLs (100–1k per message) or store batch in blob and pass reference. |
| Rate limit across workers | Yes | Medium | Redis (or similar) with atomic ops for “last request time” or token bucket per domain. |
| Storage cost at billions | Yes | Medium | Partition, cheap object store, columnar format, retention. POC at 1M is cheap. |
| Weird HTML breaking parser | Unknown | Medium | Part 1 is already generic; on parse failure log/store raw for debug, mark success=false and move on. |
| Cloud quotas | Yes | Medium | Ask for quota early; design for multiple queues/sharding if one queue hits limits. |
| Team bandwidth | Yes | Hard | Clear ownership (below), stick to POC scope, defer nice-to-haves. |

---

## 4. Rough estimates

| Milestone | Time | Notes |
|-----------|------|--------|
| Ingestion + queue + basic worker (1–2) | 2–3 weeks | 1 backend. |
| Robots.txt + rate limiting (3–4) | 1–2 weeks | Same person; depends on Redis/infra. |
| Storage + schema + config (5–6) | 2–3 weeks | Backend, maybe data. |
| Retries, DLQ (7) | ~1 week | Backend. |
| Monitoring (8) | 1–2 weeks | Platform or backend. |
| POC run and validation (9) | ~1 week | Everyone; fix issues, document. |
| **POC done** | **~8–12 weeks** | From kickoff to “1M URLs in storage and queryable”. |
| **First prod release** (billions, SLOs, runbooks) | **+8–16 weeks** after POC | Depends on scale-up and how formal we go. |

Assumes one full-time backend, part-time platform/data, no huge unknown blockers.

---

## 5. Phased plan

- **Phase 1 (weeks 1–4):** Ingestion, queue, workers calling Part 1, basic write to storage. No robots/rate limit yet; test on one domain.

- **Phase 2 (weeks 5–6):** Robots.txt, per-domain rate limit, config. Run with 3–5 domains and 100k–500k URLs.

- **Phase 3 (weeks 7–8):** Retries, DLQ, monitoring, dashboard, alerts. Full 1M POC run; fix and document.

- **Phase 4 (after POC):** Scale to 10M+ then billions; formal SLOs, runbooks, cost tuning, handoff.

---

## 6. How we know the POC succeeded

- **Function:** 1M URLs ingested; &gt;90% crawled and written with non-null metadata where the page had it.
- **Correctness:** Spot-check 50–100 URLs vs Part 1 single-URL output; schema matches; topics look sane.
- **Performance:** Throughput in the ballpark (e.g. 100–500 URLs/min per worker with delay); 1M done in under a week with POC worker count.
- **Reliability:** No dropped successful crawls; failed URLs in DLQ; &lt;10% error rate for “good” domains.
- **Ops:** Dashboard and alerts exist; at least one runbook (e.g. queue not draining, high errors).
- **Cost:** Rough cost per URL written down; acceptable for POC (e.g. within 2x of rough prod target).

Sign-off: tech/product lead looks at metrics and sample data and agrees we’re good to move to production scaling.

---

## 7. Who owns what

| Area | Owner | Responsibilities |
|------|--------|-------------------|
| Crawl pipeline | Backend | Ingestion, queue, workers, Part 1, robots, rate limit, retries, DLQ. |
| Storage / schema | Backend or Data | Schema, write path, partitioning, retention; maybe analytics. |
| Config / tooling | Backend or DevOps | Config store, overrides, blacklist; scripts to run batches. |
| Platform / monitoring | Platform or DevOps | Metrics, logs, dashboards, alerts, runbooks; queue, Redis, compute. |
| Product / quality | Lead | POC scope, acceptance, prioritization; SLA with stakeholders. |

RACI: pipeline and storage are Responsible; platform Accountable for availability of queue and monitoring; product Consulted on scope, Informed on status.

---

## 8. Release: POC to production

**Environments:** Dev (local or shared queue/storage), Staging (smaller mirror of prod, same code path), Prod (full volume, SLOs, change control).

**Stages:**  
1. Dev — merge after review, CI green.  
2. Staging — deploy, run a 10k batch, check metrics and data.  
3. Canary — in prod, turn on new version for a subset (e.g. one domain or 5% of workers); compare errors and latency.  
4. Full rollout — all workers; watch 24–48h; close release.

**Rollback:** Revert config (delay, blacklist) without deploy. For code, keep previous image and switch back if we see error/latency spikes. No destructive schema changes without a backward-compatible migration.

**Quality gates:** Tests green, no known critical bugs, staging run done, runbook updated, on-call identified for first 48h.

---

## 9. Resources and time

| Resource | POC (0–12 weeks) | First prod release (+8–16 weeks) |
|----------|-------------------|-----------------------------------|
| Backend | 1 FTE | 1–2 FTE |
| Platform/DevOps | 0.25–0.5 FTE | 0.5 FTE |
| Data | 0–0.25 FTE | 0.25–0.5 FTE |
| Lead | 0.1 FTE | 0.1–0.2 FTE |
| Infra | Low (1 region, 1M URLs) | Moderate (scale, more queue/storage) |
| Calendar | 8–12 weeks to POC | +8–16 weeks to prod at billions |

---

## 10. TL;DR

- **POC:** 1M URLs, 3–5 domains, full pipeline, robots.txt, basic monitoring.  
- **Steps:** Ingestion → queue/workers → robots → rate limit → storage → config → retries/DLQ → monitoring → run POC.  
- **Blockers:** Mix of easy (robots parsing, message size) and hard (site blocking, cost at scale); we handle with config, retries, and phased scale.  
- **Timeline:** POC in 8–12 weeks; prod-scale release another 8–16 weeks.  
- **Success:** 1M crawled and stored, &gt;90% success, schema correct, observability in place, cost documented.  
- **Ownership:** Backend for pipeline and storage; platform for monitoring and infra; product for scope and sign-off.

That’s the path from where we are now to POC and then to a production-ready release.
