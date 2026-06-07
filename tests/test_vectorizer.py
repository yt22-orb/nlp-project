import unittest

from nlp_project.vectorizer import TfidfVectorizer


class TfidfVectorizerTest(unittest.TestCase):
    def test_fit_transform_creates_sparse_features(self) -> None:
        vectorizer = TfidfVectorizer()
        rows = vectorizer.fit_transform(["good useful tool", "bad broken tool"])

        self.assertIn("good", rows[0])
        self.assertIn("bad", rows[1])
        self.assertIn("tool", vectorizer.vocabulary_)

    def test_transform_requires_fit(self) -> None:
        with self.assertRaises(ValueError):
            TfidfVectorizer().transform(["hello"])


if __name__ == "__main__":
    unittest.main()
