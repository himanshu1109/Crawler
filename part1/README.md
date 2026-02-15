# Part 1 — Core Crawler

Crawl a URL → get metadata + topics. Python, FastAPI. BrightEdge assignment.

## Structure

```
part1/
├── crawler/
│   ├── __init__.py      # package exports (crawl_url, CrawlResult, PageMetadata)
│   ├── schema.py        # output shape: PageMetadata, CrawlResult, to_dict()
│   ├── fetcher.py       # HTTP fetch URL → (html, status_code, error)
│   ├── parser.py        # raw HTML → BeautifulSoup
│   ├── metadata.py      # soup → title, description, body, OG, h1, etc.
│   ├── classifier.py    # metadata → list of topics (keyword extraction)
│   └── crawler.py       # orchestration: fetch → parse → metadata → topics
├── app.py               # FastAPI: GET/POST /crawl, /health, /docs
├── run_cli.py           # CLI: python run_cli.py <url> → JSON
├── requirements.txt     # requests, beautifulsoup4, fastapi, uvicorn
├── Dockerfile           # image for Cloud Run / ECS / App Service
├── test_offline.py      # sanity check without network (parse + metadata + topics)
├── examples/            # save JSON outputs for the 3 assignment URLs (for submission)
└── README.md
```

---

## Run locally

1. Go to part1:
   ```bash
   cd part1
   ```

2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```

3. CLI (one URL, JSON to stdout):
   ```bash
   python run_cli.py "https://example.com"
   ```

4. API server (use `python -m` on Windows if uvicorn not on PATH):
   ```bash
   python -m uvicorn app:app --reload --host 0.0.0.0 --port 8000
   ```
   - Docs: http://localhost:8000/docs  
   - Health: http://localhost:8000/health  
   - Crawl: http://localhost:8000/crawl?url=...

---

## 3 test URLs (assignment)

1. Amazon: `http://www.amazon.com/Cuisinart-CPT-122-Compact-2-Slice-Toaster/dp/B009GQ034C/ref=sr_1_1?s=kitchen&ie=UTF8&qid=1431620315&sr=1-1&keywords=toaster`
2. REI: `http://blog.rei.com/camp/how-to-introduce-your-indoorsy-friend-to-the-outdoors/`
3. CNN: `http://www.cnn.com/2013/06/10/politics/edward-snowden-profile/`

Save to examples/:
```bash
python run_cli.py "<url1>" > examples/amazon_toaster.json
python run_cli.py "<url2>" > examples/rei_blog.json
python run_cli.py "<url3>" > examples/cnn_snowden.json
```

---

## API response

`url`, `success`, `metadata` (title, description, body_text_preview, og_*, h1, …), `topics`, `fetched_at`, `status_code`, `error`. Same shape every time.

---

## Docker (local)

```bash
docker build -t brightedge-crawler .
docker run -p 8000:8080 brightedge-crawler
```
→ http://localhost:8000/docs

---

## Deploy

App uses `PORT` env (default 8080).

**GCP Cloud Run**
1. `gcloud auth login` + `gcloud config set project PROJECT_ID`
2. `gcloud builds submit --tag gcr.io/PROJECT_ID/brightedge-crawler .`
3. `gcloud run deploy brightedge-crawler --image gcr.io/PROJECT_ID/brightedge-crawler --platform managed --region us-central1 --allow-unauthenticated`
4. Use returned URL + `/crawl` and `/docs`

**AWS (ECS + ALB)**
1. Push image to ECR. Create ECS task definition (container port 8080).
2. Create ECS cluster. Create ALB + target group (port 8080). Listener: HTTP 80 → target group.
3. Create ECS service: task definition, 1 task, attach to ALB and target group. Security: ALB allows 80 in; tasks allow 8080 from ALB; tasks allow outbound for crawl.
4. Wait for task running and target healthy. Use ALB DNS + `/docs`, `/crawl?url=...`.
