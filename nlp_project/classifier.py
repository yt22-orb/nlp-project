"""Multinomial Naive Bayes classifier for sparse text features."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence


class MultinomialNaiveBayes:
    """A compact multinomial Naive Bayes classifier."""

    def __init__(self, *, alpha: float = 1.0) -> None:
        if alpha <= 0:
            raise ValueError("alpha must be greater than 0")
        self.alpha = alpha
        self.classes_: list[str] = []
        self.class_log_prior_: dict[str, float] = {}
        self.feature_log_prob_: dict[str, dict[str, float]] = {}
        self._unknown_log_prob: dict[str, float] = {}

    def fit(
        self,
        features: Sequence[Mapping[str, float]],
        labels: Sequence[str],
    ) -> "MultinomialNaiveBayes":
        if len(features) != len(labels):
            raise ValueError("features and labels must have the same length")
        if not features:
            raise ValueError("features must not be empty")

        label_counts = Counter(labels)
        self.classes_ = sorted(label_counts)
        vocabulary = sorted({term for row in features for term in row})
        vocabulary_size = max(len(vocabulary), 1)

        feature_totals: dict[str, Counter[str]] = {
            label: Counter() for label in self.classes_
        }
        class_feature_sum: dict[str, float] = defaultdict(float)

        for row, label in zip(features, labels, strict=True):
            for term, value in row.items():
                feature_totals[label][term] += value
                class_feature_sum[label] += value

        total_documents = len(labels)
        self.class_log_prior_ = {
            label: math.log(count / total_documents)
            for label, count in label_counts.items()
        }

        self.feature_log_prob_ = {}
        self._unknown_log_prob = {}
        for label in self.classes_:
            denominator = class_feature_sum[label] + self.alpha * vocabulary_size
            self._unknown_log_prob[label] = math.log(self.alpha / denominator)
            self.feature_log_prob_[label] = {
                term: math.log((feature_totals[label][term] + self.alpha) / denominator)
                for term in vocabulary
            }

        return self

    def predict_one(self, row: Mapping[str, float]) -> str:
        if not self.classes_:
            raise ValueError("classifier must be fit before prediction")

        scores = self.predict_log_proba_one(row)
        return max(scores, key=scores.get)

    def predict(self, features: Sequence[Mapping[str, float]]) -> list[str]:
        return [self.predict_one(row) for row in features]

    def predict_log_proba_one(self, row: Mapping[str, float]) -> dict[str, float]:
        if not self.classes_:
            raise ValueError("classifier must be fit before prediction")

        scores: dict[str, float] = {}
        for label in self.classes_:
            score = self.class_log_prior_[label]
            for term, value in row.items():
                score += value * self.feature_log_prob_[label].get(
                    term,
                    self._unknown_log_prob[label],
                )
            scores[label] = score
        return scores
