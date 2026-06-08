"""Trusted Philippine media source definitions."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class MediaSource:
    name: str
    domain: str
    search_domain: str
    outlet_id: str
    source_weight: float = 1.0
    speed_weight: float = 1.0


PHILIPPINE_MEDIA_SOURCES = (
    MediaSource("GMA News", "gmanetwork.com", "gmanetwork.com/news", "gma", 1.08, 1.06),
    MediaSource("ABS-CBN News", "abs-cbn.com", "news.abs-cbn.com/news", "abs-cbn", 1.08, 1.06),
    MediaSource("ANC", "abs-cbn.com", "news.abs-cbn.com/anc", "abs-cbn", 1.03, 1.03),
    MediaSource("Philippine Daily Inquirer", "inquirer.net", "inquirer.net", "inquirer", 1.06, 1.04),
    MediaSource("INQUIRER.net", "inquirer.net", "inquirer.net", "inquirer", 1.04, 1.04),
    MediaSource("Rappler", "rappler.com", "rappler.com", "rappler", 1.08, 1.05),
    MediaSource("Philippine Center for Investigative Journalism", "pcij.org", "pcij.org", "pcij", 1.12, 0.95),
    MediaSource("VERA Files", "verafiles.org", "verafiles.org", "vera-files", 1.15, 0.95),
    MediaSource("Manila Bulletin", "mb.com.ph", "mb.com.ph", "manila-bulletin", 1.0, 1.04),
    MediaSource("The Philippine Star", "philstar.com", "philstar.com", "philstar", 1.05, 1.04),
    MediaSource("Philstar.com", "philstar.com", "philstar.com", "philstar", 1.03, 1.04),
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
