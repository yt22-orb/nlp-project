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
        *,
        sample_weight: Sequence[float] | None = None,
        class_weight: Mapping[str, float] | None = None,
    ) -> "MultinomialNaiveBayes":
        if len(features) != len(labels):
            raise ValueError("features and labels must have the same length")
        if not features:
            raise ValueError("features must not be empty")
        if sample_weight is not None and len(sample_weight) != len(labels):
            raise ValueError("sample_weight and labels must have the same length")

        weights = list(sample_weight) if sample_weight is not None else [1.0] * len(labels)
        class_weight = class_weight or {}
        weighted_labels: list[float] = []
        for label, weight in zip(labels, weights, strict=True):
            combined_weight = weight * class_weight.get(label, 1.0)
            if combined_weight <= 0:
                raise ValueError("all sample and class weights must be greater than 0")
            weighted_labels.append(combined_weight)

        label_counts = Counter(labels)
        self.classes_ = sorted(label_counts)
        vocabulary = sorted({term for row in features for term in row})
        vocabulary_size = max(len(vocabulary), 1)

        feature_totals: dict[str, Counter[str]] = {
            label: Counter() for label in self.classes_
        }
        class_feature_sum: dict[str, float] = defaultdict(float)
        class_document_weight: dict[str, float] = defaultdict(float)

        for row, label, weight in zip(features, labels, weighted_labels, strict=True):
            class_document_weight[label] += weight
            for term, value in row.items():
                weighted_value = value * weight
                feature_totals[label][term] += weighted_value
                class_feature_sum[label] += weighted_value

        total_documents = sum(weighted_labels)
        self.class_log_prior_ = {
            label: math.log(class_document_weight[label] / total_documents)
            for label in self.classes_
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

    def predict_proba_one(self, row: Mapping[str, float]) -> dict[str, float]:
        scores = self.predict_log_proba_one(row)
        max_score = max(scores.values())
        exp_scores = {
            label: math.exp(score - max_score)
            for label, score in scores.items()
        }
        total = sum(exp_scores.values())
        return {
            label: value / total
            for label, value in exp_scores.items()
        }
