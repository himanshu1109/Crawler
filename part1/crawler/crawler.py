# Fetch URL -> parse HTML -> extract metadata -> classify topics. One entry point.

from datetime import datetime, timezone

from .fetcher import fetch_url
from .parser import parse_html
from .metadata import extract_metadata
from .classifier import classify_topics
from .schema import CrawlResult, PageMetadata


def crawl_url(url: str, timeout: int = 15) -> CrawlResult:
    fetched_at = datetime.now(timezone.utc).isoformat()

    html, status_code, error = fetch_url(url, timeout=timeout)
    if error or html is None:
        return CrawlResult(
            url=url,
            success=False,
            fetched_at=fetched_at,
            status_code=status_code,
            error=error,
        )

    soup = parse_html(html)
    if soup is None:
        return CrawlResult(
            url=url,
            success=False,
            fetched_at=fetched_at,
            status_code=status_code,
            error="Failed to parse HTML",
        )

    metadata = extract_metadata(soup)
    topics = classify_topics(metadata)

    return CrawlResult(
        url=url,
        success=True,
        metadata=metadata,
        topics=topics,
        fetched_at=fetched_at,
        status_code=status_code,
    )
