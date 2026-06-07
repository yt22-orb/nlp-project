import unittest

from nlp_project.text_processing import ngrams, preprocess, tokenize


class TextProcessingTest(unittest.TestCase):
    def test_tokenize_normalizes_words(self) -> None:
        self.assertEqual(tokenize(" NLP, isn't hard! "), ["nlp", "isn't", "hard"])

    def test_preprocess_removes_stopwords(self) -> None:
        self.assertEqual(preprocess("This is a useful NLP project"), ["useful", "nlp", "project"])

    def test_ngrams_rejects_invalid_size(self) -> None:
        with self.assertRaises(ValueError):
            ngrams(["a"], 0)


if __name__ == "__main__":
    unittest.main()
