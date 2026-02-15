# Get topics from title/description/h1/body — keyword extraction, no external APIs.

import re
from collections import Counter

from .schema import PageMetadata

STOPWORDS = frozenset(
    """
    a an the and or but in on at to for of with by from as is was are were been
    be have has had do does did will would could should may might must shall
    this that these those it its we our you your they their i me my he she
    him her his when where what which who how why all each every both few
    more most other some such no not only own same so than too very just
    can about into through during before after above below between under
    again further then once here there
    """.split()
)

MAX_TOPICS = 15
MIN_WORD_LEN = 3


def classify_topics(metadata: PageMetadata) -> list[str]:
    # mash title, description, h1, body preview together and take top words (no stopwords)
    parts = []
    if metadata.title:
        parts.append(metadata.title)
    if metadata.description:
        parts.append(metadata.description)
    if metadata.og_title and metadata.og_title != metadata.title:
        parts.append(metadata.og_title)
    if metadata.og_description and metadata.og_description != metadata.description:
        parts.append(metadata.og_description)
    if metadata.h1:
        parts.extend(metadata.h1)
    if metadata.body_text_preview:
        parts.append(metadata.body_text_preview)
    if metadata.meta_keywords:
        parts.append(metadata.meta_keywords.replace(",", " "))

    combined = " ".join(p for p in parts if p).lower()
    if not combined:
        return []

    combined = re.sub(r"[^a-z0-9\s]", " ", combined)
    words = [w for w in combined.split() if len(w) >= MIN_WORD_LEN and w not in STOPWORDS]

    if not words:
        return []

    counts = Counter(words)
    ordered = [word for word, _ in counts.most_common(MAX_TOPICS)]
    seen = set()
    topics = []
    for w in ordered:
        if w not in seen:
            seen.add(w)
            topics.append(w)
        if len(topics) >= MAX_TOPICS:
            break

    return topics
