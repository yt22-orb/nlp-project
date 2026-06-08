import unittest

from nlp_project.classifier import MultinomialNaiveBayes
from nlp_project.pipeline import train_demo_pipeline


class ClassifierTest(unittest.TestCase):
    def test_demo_pipeline_predicts_positive_text(self) -> None:
        pipeline = train_demo_pipeline()
        label, scores = pipeline.predict("Helpful support and excellent results")

        self.assertEqual(label, "positive")
        self.assertIn("positive", scores)
        self.assertIn("negative", scores)

    def test_demo_pipeline_predicts_negative_text(self) -> None:
        pipeline = train_demo_pipeline()
        label, _ = pipeline.predict("Broken confusing and frustrating process")

        self.assertEqual(label, "negative")

    def test_weighted_training_changes_prediction(self) -> None:
        classifier = MultinomialNaiveBayes()
        features = [{"shared": 1.0}, {"shared": 1.0}]
        classifier.fit(features, ["positive", "negative"], sample_weight=[4.0, 1.0])

        self.assertEqual(classifier.predict_one({"shared": 1.0}), "positive")

    def test_predict_proba_returns_normalized_probabilities(self) -> None:
        pipeline = train_demo_pipeline()
        label, probabilities = pipeline.predict_proba("Helpful support and excellent results")

        self.assertEqual(label, "positive")
        self.assertAlmostEqual(sum(probabilities.values()), 1.0)
        self.assertGreater(probabilities["positive"], probabilities["negative"])

    def test_predict_proba_marks_oov_text_unknown(self) -> None:
        pipeline = train_demo_pipeline()
        label, probabilities = pipeline.predict_proba("zzzz qqqq xxxx")

        self.assertEqual(label, "unknown")
        self.assertAlmostEqual(sum(probabilities.values()), 1.0)


if __name__ == "__main__":
    unittest.main()
