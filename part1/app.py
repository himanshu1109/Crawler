# FastAPI app — one endpoint to crawl a URL and get metadata + topics. Used for deploy.

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from crawler import crawl_url
from crawler.schema import CrawlResult


class CrawlRequest(BaseModel):
    url: str


app = FastAPI(
    title="BrightEdge Part 1 — URL Metadata Crawler",
    description="Crawl a URL and get metadata (title, description, body preview) and derived topics.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "service": "BrightEdge Part 1 Crawler",
        "docs": "/docs",
        "crawl": "GET or POST /crawl?url=... or body {\"url\": \"...\"}",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/crawl", response_model=dict)
def crawl_get(url: str = Query(..., description="URL to crawl")):
    result = crawl_url(url)
    return result.to_dict()


@app.post("/crawl", response_model=dict)
def crawl_post(body: CrawlRequest):
    url = (body.url or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="Missing or empty 'url' in body")
    result = crawl_url(url)
    return result.to_dict()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
