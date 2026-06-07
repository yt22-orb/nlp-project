"""Fetch and extract readable text from web pages."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class ArticleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self.heading = ""
        self._in_title = False
        self._in_heading = False
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {name.lower(): value or "" for name, value in attrs}
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "aside", "form"}:
            self._skip_depth += 1
        if tag == "meta":
            name = attrs_dict.get("name", "").lower()
            property_name = attrs_dict.get("property", "").lower()
            content = attrs_dict.get("content", "").strip()
            if content and property_name in {"og:title", "twitter:title"} and not self.title:
                self.title = content
            if content and (name == "description" or property_name in {"og:description", "twitter:description"}):
                self.description = content
        if tag == "title":
            self._in_title = True
        if tag == "h1":
            self._in_heading = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "aside", "form"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag == "h1":
            self._in_heading = False

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text:
            return
        if self._in_title:
            self.title = f"{self.title} {text}".strip()
            return
        if self._in_heading and len(text) >= 8:
            self.heading = f"{self.heading} {text}".strip()
            return
        if self._skip_depth:
            return
        if len(text) >= 25:
            self._chunks.append(text)

    @property
    def text(self) -> str:
        lead = " ".join(part for part in (self.description, self.heading) if part)
        return clean_text(f"{lead} {' '.join(self._chunks)}")


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_submitted_url(url: str) -> str:
    candidate = url.strip().strip("<>()[]{}\"'")
    if candidate.startswith("www."):
        candidate = f"https://{candidate}"
    if not re.match(r"^https?://", candidate, re.IGNORECASE) and "." in candidate.split("/", 1)[0]:
        candidate = f"https://{candidate}"
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Please provide a valid HTTP or HTTPS link.")
    return candidate


def fetch_url_text(url: str, *, timeout: int = 12) -> tuple[str, str]:
    url = normalize_submitted_url(url)
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("content-type", "")
            raw = response.read(1_500_000)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise ValueError(f"Could not fetch URL: {exc}") from exc

    looks_like_html = b"<html" in raw[:2000].lower() or b"<!doctype html" in raw[:2000].lower()
    if "text/html" not in content_type and "application/xhtml" not in content_type and not looks_like_html:
        raise ValueError(f"URL did not return an HTML page: {content_type or 'unknown type'}")

    html = raw.decode("utf-8", errors="replace")
    parser = ArticleHTMLParser()
    parser.feed(html)
    text = parser.text
    if len(text) < 80:
        raise ValueError("Could not extract enough article text from the URL.")
    return clean_text(parser.title or parser.heading), text
