# Fetch a URL, return (html, status_code, error). Handles timeouts and redirects.

import requests
from requests.exceptions import RequestException

DEFAULT_TIMEOUT = 15
DEFAULT_HEADERS = {
    "User-Agent": "BrightEdgeCrawler/1.0 (SEO metadata extraction; contact for questions)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_url(url: str, timeout: int = DEFAULT_TIMEOUT) -> tuple[str | None, int | None, str | None]:
    """Returns (html, status_code, error). error is None on success."""
    if not url or not url.strip():
        return None, None, "URL is empty"

    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return None, None, "URL must start with http:// or https://"

    try:
        response = requests.get(
            url,
            headers=DEFAULT_HEADERS,
            timeout=timeout,
            allow_redirects=True,
            stream=False,
        )
        response.raise_for_status()
        encoding = response.encoding or "utf-8"
        if response.apparent_encoding:
            encoding = response.apparent_encoding
        text = response.text
        if not text or len(text.strip()) == 0:
            return None, response.status_code, "Empty response body"
        return text, response.status_code, None
    except requests.exceptions.Timeout:
        return None, None, f"Request timed out after {timeout}s"
    except requests.exceptions.SSLError as e:
        return None, None, f"SSL error: {e}"
    except requests.exceptions.ConnectionError as e:
        return None, None, f"Connection error: {e}"
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else None
        return None, status, f"HTTP error: {e}"
    except RequestException as e:
        return None, None, f"Request failed: {e}"
