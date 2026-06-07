"""Trusted Philippine media source definitions."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class MediaSource:
    name: str
    domain: str
    search_domain: str


PHILIPPINE_MEDIA_SOURCES = (
    MediaSource("GMA News", "gmanetwork.com", "gmanetwork.com/news"),
    MediaSource("ABS-CBN News", "abs-cbn.com", "news.abs-cbn.com/news"),
    MediaSource("ANC", "abs-cbn.com", "news.abs-cbn.com/anc"),
    MediaSource("Philippine Daily Inquirer", "inquirer.net", "inquirer.net"),
    MediaSource("INQUIRER.net", "inquirer.net", "inquirer.net"),
    MediaSource("Rappler", "rappler.com", "rappler.com"),
    MediaSource("Philippine Center for Investigative Journalism", "pcij.org", "pcij.org"),
    MediaSource("VERA Files", "verafiles.org", "verafiles.org"),
    MediaSource("Manila Bulletin", "mb.com.ph", "mb.com.ph"),
    MediaSource("The Philippine Star", "philstar.com", "philstar.com"),
    MediaSource("Philstar.com", "philstar.com", "philstar.com"),
)


def normalize_host(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        return host[4:]
    return host


def source_for_url(url: str) -> MediaSource | None:
    host = normalize_host(url)
    for source in PHILIPPINE_MEDIA_SOURCES:
        if host == source.domain or host.endswith(f".{source.domain}"):
            return source
    return None
