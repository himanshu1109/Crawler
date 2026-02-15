# One schema for all pages — title, description, body, OG, topics, etc.

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class PageMetadata:
    title: Optional[str] = None
    description: Optional[str] = None
    body_text: Optional[str] = None
    body_text_preview: Optional[str] = None  # first 500 chars
    language: Optional[str] = None
    canonical_url: Optional[str] = None
    og_title: Optional[str] = None
    og_description: Optional[str] = None
    og_image: Optional[str] = None
    og_type: Optional[str] = None
    meta_keywords: Optional[str] = None
    h1: Optional[list[str]] = None
    other_meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class CrawlResult:
    url: str
    success: bool
    metadata: Optional[PageMetadata] = None
    topics: list[str] = field(default_factory=list)
    fetched_at: Optional[str] = None
    status_code: Optional[int] = None
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "success": self.success,
            "metadata": self._metadata_to_dict() if self.metadata else None,
            "topics": self.topics,
            "fetched_at": self.fetched_at,
            "status_code": self.status_code,
            "error": self.error,
        }

    def _metadata_to_dict(self) -> dict[str, Any]:
        if not self.metadata:
            return {}
        m = self.metadata
        return {
            "title": m.title,
            "description": m.description,
            "body_text_preview": m.body_text_preview,
            "language": m.language,
            "canonical_url": m.canonical_url,
            "og_title": m.og_title,
            "og_description": m.og_description,
            "og_image": m.og_image,
            "og_type": m.og_type,
            "meta_keywords": m.meta_keywords,
            "h1": m.h1,
            "other_meta": m.other_meta,
        }
