"""Local crowdsource queue for recent article leads."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from nlp_project.sources import source_for_url


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
SUBMISSIONS_FILE = DATA_DIR / "crowdsource_submissions.jsonl"
MAX_SUBMISSIONS = 500


def add_crowdsource_submission(*, url: str, caption: str = "", note: str = "") -> dict[str, object]:
    normalized_url = normalize_lead_url(url)
    source = source_for_url(normalized_url)
    submitted_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    item: dict[str, object] = {
        "id": submission_id(normalized_url, submitted_at),
        "url": normalized_url,
        "source": source.name if source else urlparse(normalized_url).netloc,
        "trusted_source": bool(source),
        "caption": compact_text(caption, limit=700),
        "note": compact_text(note, limit=700),
        "submitted_at": submitted_at,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with SUBMISSIONS_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(item, ensure_ascii=True) + "\n")
    trim_submissions_file()
    return item


def load_crowdsource_submissions(*, limit: int = 50) -> list[dict[str, object]]:
    if not SUBMISSIONS_FILE.is_file():
        return []
    items: list[dict[str, object]] = []
    with SUBMISSIONS_FILE.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(item, dict):
                items.append(item)
    return items[-limit:][::-1]


def normalize_lead_url(url: str) -> str:
    value = url.strip()
    if not value:
        raise ValueError("Paste a recent article link first.")
    if "://" not in value:
        value = f"https://{value}"
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or "." not in parsed.netloc:
        raise ValueError("Use a valid article URL.")
    return parsed.geturl()


def compact_text(value: str, *, limit: int) -> str:
    return " ".join(value.split())[:limit]


def submission_id(url: str, submitted_at: str) -> str:
    return hashlib.sha1(f"{url}|{submitted_at}".encode("utf-8")).hexdigest()[:14]


def trim_submissions_file() -> None:
    if not SUBMISSIONS_FILE.is_file():
        return
    lines = SUBMISSIONS_FILE.read_text(encoding="utf-8").splitlines()
    if len(lines) <= MAX_SUBMISSIONS:
        return
    SUBMISSIONS_FILE.write_text("\n".join(lines[-MAX_SUBMISSIONS:]) + "\n", encoding="utf-8")
