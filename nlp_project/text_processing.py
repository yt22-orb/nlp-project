"""Text preprocessing helpers for simple NLP pipelines."""

from __future__ import annotations

import re
from collections.abc import Iterable

TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")

ENGLISH_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "with",
    }
)

FILIPINO_STOPWORDS = frozenset(
    {
        "ang",
        "angmga",
        "at",
        "ay",
        "bilang",
        "dahil",
        "ga",
        "habang",
        "hindi",
        "iyon",
        "ito",
        "kanila",
        "kapag",
        "kay",
        "kaya",
        "kung",
        "lahat",
        "mga",
        "mula",
        "na",
        "nang",
        "ng",
        "ni",
        "nila",
        "nito",
        "noon",
        "o",
        "pa",
        "para",
        "pero",
        "sa",
        "sila",
        "siya",
        "taong",
        "tulad",
        "upang",
    }
)

DEFAULT_STOPWORDS = ENGLISH_STOPWORDS

LANGUAGE_STOPWORDS: dict[str, frozenset[str]] = {
    "english": ENGLISH_STOPWORDS,
    "filipino": FILIPINO_STOPWORDS,
    "multilingual": ENGLISH_STOPWORDS | FILIPINO_STOPWORDS,
}


def normalize(text: str) -> str:
    """Lowercase text and collapse whitespace."""
    return " ".join(text.lower().strip().split())


def tokenize(text: str) -> list[str]:
    """Return lowercase word-like tokens."""
    return TOKEN_RE.findall(normalize(text))


def remove_stopwords(
    tokens: Iterable[str],
    stopwords: frozenset[str] = DEFAULT_STOPWORDS,
) -> list[str]:
    """Remove common stopwords from a token stream."""
    return [token for token in tokens if token not in stopwords]


def preprocess(text: str, *, keep_stopwords: bool = False) -> list[str]:
    """Tokenize text and optionally remove stopwords."""
    tokens = tokenize(text)
    if keep_stopwords:
        return tokens
    return remove_stopwords(tokens)


def preprocess_for_language(
    text: str,
    *,
    language_mode: str = "multilingual",
    keep_stopwords: bool = False,
) -> list[str]:
    """Tokenize text using language-aware stopword filtering."""
    tokens = tokenize(text)
    if keep_stopwords:
        return tokens
    stopwords = LANGUAGE_STOPWORDS.get(language_mode, LANGUAGE_STOPWORDS["multilingual"])
    return remove_stopwords(tokens, stopwords)


def ngrams(tokens: list[str], n: int) -> list[tuple[str, ...]]:
    """Build n-grams from a token list."""
    if n <= 0:
        raise ValueError("n must be greater than 0")
    return [tuple(tokens[index : index + n]) for index in range(len(tokens) - n + 1)]
