# Turn raw HTML into a BeautifulSoup doc. Tries html.parser first, then lxml.

from bs4 import BeautifulSoup, FeatureNotFound

PARSERS = ["html.parser", "lxml", "html5lib"]


def parse_html(html: str) -> BeautifulSoup | None:
    if not html or not html.strip():
        return None
    for parser in PARSERS:
        try:
            return BeautifulSoup(html, parser)
        except FeatureNotFound:
            continue
    return BeautifulSoup(html, "html.parser")
