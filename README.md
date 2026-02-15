# BrightEdge Assignment

Assignment: crawl URLs, get metadata and topics, then design how to run it at scale (billions of URLs) and how to get to a production-ready release.

---

## What each part is

| Part | What it is |
|------|------------|
| **part1** | Core crawler. Python + FastAPI. Give it a URL → get title, description, body snippet, OG meta, and a list of topics. Run locally (CLI or API) or deploy (GCP Cloud Run, AWS ECS). See [part1/README.md](part1/README.md). |
| **part2** | Design doc for scaling the crawler to billions of URLs: how URLs get in (file/MySQL → queue), how workers crawl with rate limits and robots.txt, unified schema, storage, config, SLOs, monitoring. See [part2/DESIGN.md](part2/DESIGN.md). |
| **part3** | POC and release doc: what “POC done” means, steps to get there, blockers, estimates, schedule, who owns what, release plan, resources. See [part3/POC_AND_RELEASE.md](part3/POC_AND_RELEASE.md). |

Start with part1 (run the crawler), then part2 (design), then part3 (plan to production).
