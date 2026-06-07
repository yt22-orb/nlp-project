"""Text preprocessing helpers for simple NLP pipelines."""

from __future__ import annotations

import re
from collections.abc import Iterable

TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")

DEFAULT_STOPWORDS = frozenset(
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


def ngrams(tokens: list[str], n: int) -> list[tuple[str, ...]]:
    """Build n-grams from a token list."""
    if n <= 0:
        raise ValueError("n must be greater than 0")
    return [tuple(tokens[index : index + n]) for index in range(len(tokens) - n + 1)]
