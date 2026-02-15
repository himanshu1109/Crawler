# Part 2 — Design: Scaling to Billions of URLs

How we’d run the Part 1 crawler at scale: billions of URLs in, unified storage out, with politeness (robots.txt), config, and clear SLOs/monitoring.

---

## 1. Inputs and Outputs

**Input:** Billions of URLs per year/month (e.g. July: amazon, walmart, bestbuy, …) from text files and/or MySQL.

**Output:** Metadata (and optionally content) in one schema, queryable for millions of reads. Design for cost, performance, and availability.

---

## 2. High-Level Architecture

```
  URL sources          Ingestion              Crawl orchestration
  (file / MySQL)  -->  (batch → queue)  -->   workers + rate limit + robots.txt
                                                      |
                                                      v
  Monitoring  <-->  Storage (metadata + optional content)  <--  Part 1 crawler
```

- **Ingestion:** Stream URLs from file/DB into a queue (SQS, Pub/Sub, Service Bus) in batches so we never load billions into memory.
- **Workers:** Pull from queue, respect per-domain delay and robots.txt, call Part 1, write to storage.
- **Storage:** One schema, partitioned by time/domain. Metadata for fast reads; raw HTML/body in object storage only if we need it.
- **Monitoring:** Queue depth, throughput, errors, latency, cost — and alerts when things go wrong.

---

## 3. Ingestion

**Sources:**  
- **Files:** One URL per line, stream and push in chunks (e.g. 1k–10k per message).  
- **MySQL:** Table(s) by year/month/domain; a job reads new rows and publishes to the queue (or use CDC if we have it).

**Batching:** Send URLs in batches per message to cut down on queue overhead. Optionally group by domain (e.g. FIFO queue with message group = domain) so one consumer can keep per-domain rate limits straight.

**Prioritization:** Separate queue or a priority attribute for high-priority domains. Workers drain high-priority first.

**Backpressure:** If queue depth grows faster than we crawl, we either add workers (within politeness limits) or throttle ingestion so we don’t blow up delay and cost.

**Dedupe:** Normalize URL and check “already queued this month” (e.g. Redis or a small table) before enqueueing. Write results idempotent by (url, crawl_date) so re-crawling overwrites instead of duplicating.

---

## 4. Crawl Orchestration

**Workers:** Stateless processes (containers or Lambda-style). Each: pull batch from queue → for each URL check robots + rate limit → call Part 1 → write result; on failure retry or send to DLQ.

**Scaling:** More workers help only up to the point where we’re already hitting per-domain caps. Throughput is effectively capped by the sum of those caps across domains.

**Queue:** Main queue with visibility timeout and redelivery. After N retries, move to a DLQ for inspection. Optionally a separate queue just for refreshing robots.txt so it doesn’t block the main crawl queue.

**Rate limiting:** Shared store (e.g. Redis) keyed by domain — token bucket or “last request time”. Before crawling, worker checks robots and rate limit; if not allowed or not yet time, re-queue with delay.

---

## 5. Robots.txt and Politeness

**Fetch & cache:** For each origin (scheme + host), fetch robots.txt once per TTL (e.g. 24h), cache in Redis or a small DB. Use a lightweight HTTP client and a standard parser (e.g. urllib.robotparser) for Allow/Disallow/Crawl-delay.

**Before crawling:** Check if the path is allowed for our user-agent. If not, skip (and optionally log). If Crawl-delay is present, use it; otherwise use a configurable default (e.g. 1–2s between requests per domain).

**Config overrides:** Per-domain overrides (e.g. amazon: 3s, walmart: 2s) in config or parameter store. Keep the same User-agent we use in Part 1 and document it so site owners can whitelist if they want.

---

## 6. Unified Data Schema

One record shape for every page. Part 1’s CrawlResult + PageMetadata are the base; we add pipeline fields:

- **Identity:** url, crawl_id/batch_id, fetched_at, success, status_code, error  
- **Metadata:** title, description, body_text (optional), body_text_preview, language, canonical_url, og_*, meta_keywords, h1, other_meta  
- **Derived:** topics  
- **Pipeline:** domain, year_month (for partitioning)

Part 1 already gives us most of this. The write layer adds domain, year_month, crawl_id and decides what goes to the “metadata” store vs the “content” store (see Storage).

---

## 7. Storage

**Metadata:** Needs to support millions of reads. Options: managed DB (BigQuery, Snowflake, or a wide-column store with partition key year_month/domain) or data lake (Parquet in S3/GCS/ADLS + Athena or external tables). Partition by year_month and optionally domain so we can drop or archive old data easily.

**Content (optional):** Raw HTML and/or full body_text only when we need it (compliance, re-processing). Object storage keyed by e.g. year_month/domain/url_hash. Cheaper tier, longer retention policy.

**Retention:** e.g. hot metadata 24 months, content 12 months; automate archival/deletion to control cost.

**Cost:** Compress (e.g. gzip for Parquet). Don’t store full HTML for every URL if most reads only need metadata.

---

## 8. Configurability

Central config (repo file or parameter store):  
- **Global:** default crawl delay, timeout, user-agent, max retries.  
- **Per-domain:** delay override, timeout override, blacklist (never crawl).  
- **Per batch:** year_month, priority, which domains to include.

Part 1 already has a 15s timeout; we make it overridable per domain for slow sites. Retries: 2–3 with backoff, then DLQ. Blacklist for domains we know we shouldn’t hit.

---

## 9. SLOs and SLAs

**Internal targets (example):**  
- Crawl availability: 99.5% of crawl windows finish without full pipeline failure.  
- Throughput: hit target URLs/day for the month within ~10%.  
- Latency: P95 per URL (fetch + parse + write) &lt; 30s.  
- Error rate: &lt; 5% non-retryable failures (after retries).  
- Freshness: metadata in queryable store within ~5 min of successful crawl.

**Stakeholder SLA (example):** Read path 99.9% available; URLs for month M crawled and available by end of M+1; metadata populated when present on page.

**Error budget:** e.g. 0.5% unavailability per month. When we burn it, we focus on reliability over new features.

---

## 10. Monitoring

**Metrics:**  
- Ingestion: URLs enqueued/sec, queue depth, DLQ depth, lag (last from source vs last enqueued).  
- Crawl: URLs/sec (global and per domain), latency P50/P95/P99, success vs failure, retries, robots.txt cache hit/refresh.  
- Storage: write latency, write errors, size per partition.  
- Business: URLs/day, backlog, rough cost per URL.

**Tools:** Prometheus + Grafana or cloud (CloudWatch, etc.). Centralized logs with url, domain, batch_id, error. Alerts on SLO burn, queue depth, error spike, pipeline down. Optional: tracing per URL for debugging slow/failed crawls.

**Dashboards:** (1) Pipeline health — queue, throughput, workers. (2) Crawl — req/s by domain, latency, success/error. (3) SLO and error budget. (4) Cost.

---

## 11. Summary

| Area | Choice |
|------|--------|
| Ingestion | File/MySQL → batch → queue; dedupe and backpressure. |
| Orchestration | Stateless workers, per-domain rate limit, Part 1 per URL. |
| Robots.txt | Fetch and cache per origin; apply rules and crawl-delay; config overrides. |
| Schema | One record (Part 1 + domain, year_month, crawl_id). |
| Storage | Metadata in DB/lake (partitioned); content in object store only if needed; retention and tiering. |
| Config | Global + per-domain in parameter store. |
| SLOs | Availability, throughput, latency, error rate, freshness; error budget. |
| Monitoring | Metrics, logs, alerts, dashboards. |

This gets us from billions of URLs in to millions of reads out while keeping cost, performance, and availability in check.
