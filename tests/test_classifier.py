import unittest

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


if __name__ == "__main__":
    unittest.main()
