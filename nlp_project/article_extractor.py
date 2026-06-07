"""Fetch and extract readable text from web pages."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ArticleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self._in_title = False
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg", "nav", "footer"}:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg", "nav", "footer"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text:
            return
        if self._in_title:
            self.title = f"{self.title} {text}".strip()
            return
        if self._skip_depth:
            return
        if len(text) >= 35:
            self._chunks.append(text)

    @property
    def text(self) -> str:
        return clean_text(" ".join(self._chunks))


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_url_text(url: str, *, timeout: int = 12) -> tuple[str, str]:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"
            )
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("content-type", "")
            raw = response.read(1_500_000)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise ValueError(f"Could not fetch URL: {exc}") from exc

    if "text/html" not in content_type and "application/xhtml" not in content_type:
        raise ValueError(f"URL did not return an HTML page: {content_type or 'unknown type'}")

    html = raw.decode("utf-8", errors="replace")
    parser = ArticleHTMLParser()
    parser.feed(html)
    text = parser.text
    if len(text) < 80:
        raise ValueError("Could not extract enough article text from the URL.")
    return parser.title, text
