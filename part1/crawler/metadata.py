# Pull title, description, body, OG, h1, etc. from parsed HTML into PageMetadata.

import re
from bs4 import BeautifulSoup

from .schema import PageMetadata

BODY_MAX_CHARS = 50_000
BODY_PREVIEW_CHARS = 500


def extract_metadata(soup: BeautifulSoup) -> PageMetadata:
    meta = PageMetadata()

    # title
    tag = soup.find("title")
    meta.title = (tag.get_text(strip=True) or None) if tag else None

    # description
    desc_tag = soup.find("meta", attrs={"name": "description"})
    if not desc_tag:
        desc_tag = soup.find("meta", attrs={"property": "description"})
    meta.description = _get_meta_content(desc_tag)

    # lang
    html_tag = soup.find("html")
    if html_tag and html_tag.get("lang"):
        meta.language = html_tag["lang"].strip() or None

    # canonical
    canon = soup.find("link", attrs={"rel": "canonical"})
    meta.canonical_url = canon.get("href", "").strip() or None if canon else None

    # Open Graph
    meta.og_title = _get_meta_content(soup.find("meta", attrs={"property": "og:title"}))
    meta.og_description = _get_meta_content(
        soup.find("meta", attrs={"property": "og:description"})
    )
    meta.og_image = _get_meta_content(soup.find("meta", attrs={"property": "og:image"}))
    meta.og_type = _get_meta_content(soup.find("meta", attrs={"property": "og:type"}))

    # keywords
    kw = soup.find("meta", attrs={"name": "keywords"})
    meta.meta_keywords = _get_meta_content(kw)

    # h1s
    h1_tags = soup.find_all("h1")
    meta.h1 = [h.get_text(strip=True) for h in h1_tags if h.get_text(strip=True)]

    # body text
    body_tag = soup.find("body")
    if body_tag:
        raw_text = body_tag.get_text(separator=" ", strip=True)
        raw_text = re.sub(r"\s+", " ", raw_text)
        meta.body_text = raw_text[:BODY_MAX_CHARS] if raw_text else None
        meta.body_text_preview = (
            (raw_text[:BODY_PREVIEW_CHARS] + ("..." if len(raw_text) > BODY_PREVIEW_CHARS else ""))
            if raw_text
            else None
        )

    # any other meta (name or property)
    for tag in soup.find_all("meta", attrs={"content": True}):
        name = tag.get("name") or tag.get("property")
        if name and name not in (
            "description",
            "keywords",
            "og:title",
            "og:description",
            "og:image",
            "og:type",
        ):
            meta.other_meta[name] = tag.get("content", "").strip()

    return meta


def _get_meta_content(tag) -> str | None:
    if not tag:
        return None
    content = tag.get("content")
    if content is None:
        return None
    s = str(content).strip()
    return s or None
