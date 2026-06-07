"""Corroboration engine for Philippine media validation reports."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import quote_plus, urljoin, urlparse
from urllib.request import Request, urlopen

from nlp_project.article_extractor import clean_text, fetch_url_text, normalize_submitted_url
from nlp_project.sources import PHILIPPINE_MEDIA_SOURCES, source_for_url
from nlp_project.text_processing import ngrams, preprocess_for_language


URL_RE = re.compile(
    r"(?P<url>https?://[^\s<>()]+|www\.[^\s<>()]+|[a-z0-9.-]+\.[a-z]{2,}(?:/[^\s<>()]*)?)",
    re.IGNORECASE,
)
SEARCH_TIMEOUT = 8
ARTICLE_TIMEOUT = 8
MAX_WORKERS = 12
MAX_MATCHES = 14


@dataclass
class SourceMatch:
    source: str
    title: str
    url: str
    published: str
    similarity: float
    snippet: str = ""
    matched_terms: list[str] | None = None
    query: str = ""
    source_search_url: str = ""


@dataclass
class ValidationReport:
    input_type: str
    language_mode: str
    submitted_source: str | None
    extracted_title: str
    analyzed_text: str
    verdict: str
    confidence: float
    summary: str
    claims: list[str]
    search_queries: list[str]
    matches: list[SourceMatch]
    checked_sources: list[str]
    generated_at: str

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["matches"] = [asdict(match) for match in self.matches]
        return data


def validate_content(
    content: str,
    *,
    input_mode: str | None = None,
    language_mode: str = "multilingual",
) -> ValidationReport:
    content = content.strip()
    if not content:
        raise ValueError("Please provide a link or text to verify.")

    url_candidate = extract_url_candidate(content)
    explicit_mode = (input_mode or "").strip().lower()
    if explicit_mode not in {"text", "url"}:
        explicit_mode = ""
    input_type = explicit_mode or (
        "url" if url_candidate and is_probable_standalone_url(content, url_candidate) else "text"
    )
    submitted_source = None
    extracted_title = ""

    if input_type == "url":
        url_candidate = normalize_submitted_url(url_candidate or content)
        submitted_source_obj = source_for_url(url_candidate)
        submitted_source = submitted_source_obj.name if submitted_source_obj else urlparse(url_candidate).netloc
        extracted_title, analyzed_text = fetch_url_text(url_candidate)
        query_text = f"{extracted_title} {analyzed_text[:800]}"
    else:
        analyzed_text = clean_text(content)
        query_text = analyzed_text

    if len(analyzed_text) < 20:
        raise ValueError("Please provide more text so the verifier has enough context.")

    claims = extract_claims(query_text)
    search_queries = build_search_queries(query_text, claims, language_mode=language_mode)
    matches = search_media_sources(search_queries, analyzed_text, language_mode=language_mode)
    verdict, confidence, summary = make_verdict(matches, submitted_source)

    return ValidationReport(
        input_type=input_type,
        language_mode=language_mode,
        submitted_source=submitted_source,
        extracted_title=extracted_title,
        analyzed_text=analyzed_text[:1200],
        verdict=verdict,
        confidence=confidence,
        summary=summary,
        claims=claims,
        search_queries=search_queries,
        matches=matches,
        checked_sources=[source.name for source in PHILIPPINE_MEDIA_SOURCES],
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )


def build_search_query(text: str) -> str:
    return build_search_queries(text, extract_claims(text))[0]


def build_search_queries(
    text: str,
    claims: list[str] | None = None,
    *,
    language_mode: str = "multilingual",
) -> list[str]:
    claims = claims or []
    queries: list[str] = []
    for claim in claims[:3]:
        query = keyword_query(claim, max_terms=8, language_mode=language_mode)
        if query and query not in queries:
            queries.append(query)

    overall_query = keyword_query(text, max_terms=10, language_mode=language_mode)
    if overall_query and overall_query not in queries:
        queries.append(overall_query)

    proper_nouns = extract_named_terms(text)
    if proper_nouns:
        entity_query = " ".join(proper_nouns[:6])
        if entity_query not in queries:
            queries.append(entity_query)

    return queries[:5] or [keyword_query(text, max_terms=8, language_mode=language_mode)]


def keyword_query(text: str, *, max_terms: int, language_mode: str = "multilingual") -> str:
    tokens = [
        token
        for token in preprocess_for_language(text, language_mode=language_mode)
        if len(token) > 2 and not token.isdigit()
    ]
    counts: dict[str, int] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1

    ranked = sorted(counts, key=lambda token: (-counts[token], -len(token), token))
    return " ".join(ranked[:max_terms])


def extract_claims(text: str) -> list[str]:
    normalized = clean_text(text)
    candidates = re.split(r"(?<=[.!?])\s+|\n+", normalized)
    claims = [
        sentence.strip()
        for sentence in candidates
        if len(sentence.split()) >= 5
    ]
    if claims:
        return claims[:5]
    return [normalized] if normalized else []


def extract_named_terms(text: str) -> list[str]:
    terms = re.findall(r"\b[A-Z][A-Za-z0-9]*(?:[-\s]+[A-Z][A-Za-z0-9]*){0,4}\b", text)
    cleaned: list[str] = []
    for term in terms:
        term = re.sub(r"^(?:A|An|The|This)\s+", "", term).strip()
        if len(term) <= 2 or term.lower() in {"the", "this"}:
            continue
        if term not in cleaned:
            cleaned.append(term)
    return cleaned


def search_media_sources(
    queries: list[str],
    original_text: str,
    *,
    language_mode: str = "multilingual",
) -> list[SourceMatch]:
    matches: list[SourceMatch] = []
    seen_urls: set[str] = set()
    query_list = [query for query in queries if query.strip()]
    jobs = [
        (source, query)
        for source in PHILIPPINE_MEDIA_SOURCES
        for query in query_list
    ]

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {
            executor.submit(fetch_source_query_items, source.search_domain, query): (source, query)
            for source, query in jobs
        }
        for future in as_completed(future_map):
            source, query = future_map[future]
            try:
                items = future.result()
            except Exception:
                continue
            for item in items[:3]:
                url = normalize_url(item.get("link", ""))
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                title = clean_text(item.get("title", "Untitled"))
                snippet = strip_html(item.get("description", ""))
                comparison_text = f"{title} {snippet}"
                similarity, matched_terms = claim_similarity(
                    original_text,
                    comparison_text,
                    language_mode=language_mode,
                )
                if 0.06 <= similarity < 0.18:
                    enriched = enrich_match_text(url, comparison_text)
                    if enriched != comparison_text:
                        similarity, matched_terms = claim_similarity(
                            original_text,
                            enriched,
                            language_mode=language_mode,
                        )
                        snippet = snippet or enriched[:240]
                if similarity >= 0.08:
                    matches.append(
                        SourceMatch(
                            source=source.name,
                            title=title,
                            url=url,
                            published=item.get("pubDate", ""),
                            similarity=round(similarity, 3),
                            snippet=snippet,
                            matched_terms=matched_terms,
                            query=query,
                            source_search_url=build_source_search_url(source.search_domain, query),
                        )
                    )

    return sorted(matches, key=lambda match: match.similarity, reverse=True)[:MAX_MATCHES]


def fetch_source_query_items(search_domain: str, query: str) -> list[dict[str, str]]:
    source_query = f"{query} site:{search_domain}"
    feed_url = "https://news.google.com/rss/search?q=" + quote_plus(source_query)
    return fetch_google_news_items(feed_url)


@lru_cache(maxsize=256)
def fetch_google_news_items(feed_url: str) -> list[dict[str, str]]:
    request = Request(feed_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=SEARCH_TIMEOUT) as response:
        xml_bytes = response.read(750_000)

    root = ET.fromstring(xml_bytes)
    items: list[dict[str, str]] = []
    for item in root.findall(".//item"):
        item_data: dict[str, str] = {}
        for child in item:
            tag = child.tag.rsplit("}", 1)[-1]
            item_data[tag] = child.text or ""
        items.append(item_data)
    return items


def text_similarity(left: str, right: str) -> float:
    return claim_similarity(left, right)[0]


def claim_similarity(
    left: str,
    right: str,
    *,
    language_mode: str = "multilingual",
) -> tuple[float, list[str]]:
    left_token_list = preprocess_for_language(left, language_mode=language_mode)
    right_token_list = preprocess_for_language(right, language_mode=language_mode)
    left_tokens = set(left_token_list)
    right_tokens = set(right_token_list)
    if not left_tokens or not right_tokens:
        return 0.0, []
    intersection = len(left_tokens & right_tokens)
    union = len(left_tokens | right_tokens)
    matched_terms = sorted(left_tokens & right_tokens, key=lambda token: (-len(token), token))
    jaccard = intersection / union
    coverage = intersection / len(left_tokens)
    reverse_coverage = intersection / len(right_tokens)
    bigram_overlap = ngram_overlap(left_token_list, right_token_list, 2)
    trigram_overlap = ngram_overlap(left_token_list, right_token_list, 3)
    entity_bonus = entity_overlap_bonus(left, right)
    phrase_bonus = phrase_overlap_bonus(left, right, language_mode=language_mode)
    score = (
        (jaccard * 0.32)
        + (coverage * 0.26)
        + (reverse_coverage * 0.14)
        + (bigram_overlap * 0.08)
        + (trigram_overlap * 0.08)
        + entity_bonus
        + phrase_bonus
    )
    return min(score, 1.0), matched_terms[:10]


def phrase_overlap_bonus(left: str, right: str, *, language_mode: str = "multilingual") -> float:
    left_tokens = preprocess_for_language(left, language_mode=language_mode)
    right_text = " ".join(preprocess_for_language(right, language_mode=language_mode))
    bonus = 0.0
    for size in (4, 3, 2):
        for index in range(len(left_tokens) - size + 1):
            phrase = " ".join(left_tokens[index : index + size])
            if phrase in right_text:
                bonus += 0.04 * size
                return min(bonus, 0.2)
    return bonus


def ngram_overlap(left_tokens: list[str], right_tokens: list[str], size: int) -> float:
    left_ngrams = set(ngrams(left_tokens, size)) if len(left_tokens) >= size else set()
    right_ngrams = set(ngrams(right_tokens, size)) if len(right_tokens) >= size else set()
    if not left_ngrams or not right_ngrams:
        return 0.0
    return len(left_ngrams & right_ngrams) / len(left_ngrams)


def entity_overlap_bonus(left: str, right: str) -> float:
    left_entities = {term.lower() for term in extract_named_terms(left)}
    right_entities = {term.lower() for term in extract_named_terms(right)}
    if not left_entities or not right_entities:
        return 0.0
    overlap = len(left_entities & right_entities)
    return min(0.18, overlap * 0.06)


def enrich_match_text(url: str, fallback: str) -> str:
    try:
        title, text = fetch_url_text(url, timeout=ARTICLE_TIMEOUT)
    except Exception:
        return fallback
    return clean_text(f"{fallback} {title} {text[:900]}")


def normalize_url(url: str) -> str:
    if not url:
        return ""
    return urljoin("https://news.google.com/", url)


def build_source_search_url(search_domain: str, query: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(f"{query} site:{search_domain}")


def extract_url_candidate(content: str) -> str | None:
    match = URL_RE.search(content.strip())
    return match.group("url").rstrip(".,;:!?") if match else None


def is_probable_standalone_url(content: str, candidate: str) -> bool:
    stripped = content.strip()
    return stripped == candidate or stripped.strip("<>()[]{}\"'") == candidate


def strip_html(html: str) -> str:
    parser = TextOnlyHTMLParser()
    parser.feed(html)
    return clean_text(" ".join(parser.parts))


class TextOnlyHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.parts.append(text)


def make_verdict(matches: list[SourceMatch], submitted_source: str | None) -> tuple[str, float, str]:
    strong_matches = [match for match in matches if match.similarity >= 0.18]
    source_count = len({match.source for match in strong_matches})
    top_scores = sorted((match.similarity for match in strong_matches), reverse=True)[:5]
    average_top_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
    best_score = top_scores[0] if top_scores else 0.0

    if source_count >= 2:
        confidence = min(0.96, 0.68 + source_count * 0.06 + average_top_score * 0.28 + best_score * 0.14)
        confidence = max(0.8, confidence)
        return (
            "Corroborated",
            round(confidence, 2),
            "Multiple Philippine media outlets have closely related coverage. Treat this as corroborated by source overlap, not as absolute proof.",
        )

    if strong_matches:
        confidence = min(0.78, 0.55 + best_score * 0.35 + (0.06 if submitted_source else 0.0))
        return (
            "Partially corroborated",
            round(confidence, 2),
            "At least one Philippine media outlet has related coverage, but the claim needs more independent confirmation.",
        )

    if submitted_source:
        return (
            "Needs review",
            0.42,
            "The submitted content source was identified, but matching coverage from the configured Philippine media outlets was limited.",
        )

    return (
        "Unverified",
        0.3,
        "No strong matching coverage was found from the configured Philippine media outlets. This should be manually reviewed before sharing.",
    )
