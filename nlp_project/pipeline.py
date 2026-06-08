"""Training and inference pipeline for the demo NLP classifier."""

from __future__ import annotations

from dataclasses import dataclass

from nlp_project.classifier import MultinomialNaiveBayes
from nlp_project.vectorizer import TfidfVectorizer

SAMPLE_TRAINING_DATA = [
    ("positive", "The team was helpful and the result was excellent."),
    ("positive", "I loved the clear writing and fast support."),
    ("positive", "The product feels polished, useful, and reliable."),
    ("positive", "This was a smooth experience with a great outcome."),
    ("negative", "The response was confusing and the tool failed."),
    ("negative", "I disliked the slow process and poor result."),
    ("negative", "The output was broken, unclear, and frustrating."),
    ("negative", "This experience felt unreliable and difficult."),
]


@dataclass
class TextClassificationPipeline:
    vectorizer: TfidfVectorizer
    classifier: MultinomialNaiveBayes

    def predict(self, text: str) -> tuple[str, dict[str, float]]:
        row = self.vectorizer.transform([text])[0]
        label = self.classifier.predict_one(row)
        scores = self.classifier.predict_log_proba_one(row)
        return label, scores

    def predict_proba(self, text: str) -> tuple[str, dict[str, float]]:
        row = self.vectorizer.transform([text])[0]
        probabilities = self.classifier.predict_proba_one(row)
        if not row:
            return "unknown", probabilities
        return max(probabilities, key=probabilities.get), probabilities


def train_demo_pipeline() -> TextClassificationPipeline:
    labels = [label for label, _ in SAMPLE_TRAINING_DATA]
    documents = [document for _, document in SAMPLE_TRAINING_DATA]

    vectorizer = TfidfVectorizer()
    features = vectorizer.fit_transform(documents)

    classifier = MultinomialNaiveBayes()
    classifier.fit(features, labels)

    return TextClassificationPipeline(vectorizer=vectorizer, classifier=classifier)
