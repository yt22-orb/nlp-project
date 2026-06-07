"""Pure-Python TF-IDF vectorizer."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence

from nlp_project.text_processing import preprocess


class TfidfVectorizer:
    """Transform text documents into sparse TF-IDF feature dictionaries."""

    def __init__(self, *, min_df: int = 1) -> None:
        if min_df <= 0:
            raise ValueError("min_df must be greater than 0")
        self.min_df = min_df
        self.vocabulary_: dict[str, int] = {}
        self.idf_: dict[str, float] = {}

    def fit(self, documents: Sequence[str]) -> "TfidfVectorizer":
        if not documents:
            raise ValueError("documents must not be empty")

        doc_count = len(documents)
        document_frequency: Counter[str] = Counter()

        for document in documents:
            document_frequency.update(set(preprocess(document)))

        terms = sorted(
            term
            for term, frequency in document_frequency.items()
            if frequency >= self.min_df
        )
        self.vocabulary_ = {term: index for index, term in enumerate(terms)}
        self.idf_ = {
            term: math.log((1 + doc_count) / (1 + document_frequency[term])) + 1
            for term in terms
        }
        return self

    def transform(self, documents: Sequence[str]) -> list[dict[str, float]]:
        if not self.vocabulary_:
            raise ValueError("vectorizer must be fit before transform")
        return [self._transform_one(document) for document in documents]

    def fit_transform(self, documents: Sequence[str]) -> list[dict[str, float]]:
        return self.fit(documents).transform(documents)

    def _transform_one(self, document: str) -> dict[str, float]:
        tokens = [token for token in preprocess(document) if token in self.vocabulary_]
        if not tokens:
            return {}

        counts = Counter(tokens)
        total = sum(counts.values())
        return {
            term: (count / total) * self.idf_[term]
            for term, count in counts.items()
        }
