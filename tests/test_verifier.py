import unittest
from unittest.mock import patch

from nlp_project.sources import source_for_url
from nlp_project.verifier import (
    SourceMatch,
    build_search_query,
    build_search_queries,
    extract_url_candidate,
    is_probable_standalone_url,
    make_verdict,
    normalize_url,
    validate_content,
)


class VerifierTest(unittest.TestCase):
    def test_build_search_query_uses_content_terms(self) -> None:
        query = build_search_query("The Senate hearing discussed education budget reforms.")

        self.assertIn("senate", query)
        self.assertIn("education", query)

    def test_build_search_queries_includes_entity_query(self) -> None:
        queries = build_search_queries("VERA Files checked a claim about Metro Manila aid.")

        self.assertTrue(any("VERA Files" in query for query in queries))

    def test_normalize_url_makes_google_news_links_absolute(self) -> None:
        url = normalize_url("/rss/articles/example")

        self.assertEqual(url, "https://news.google.com/rss/articles/example")

    def test_extract_url_candidate_accepts_bare_links(self) -> None:
        self.assertEqual(
            extract_url_candidate("rappler.com/philippines/example"),
            "rappler.com/philippines/example",
        )

    def test_standalone_url_detection_rejects_claim_text_with_domain(self) -> None:
        self.assertFalse(
            is_probable_standalone_url(
                "A post mentioned rappler.com in a longer claim.",
                "rappler.com",
            )
        )

    def test_source_for_url_matches_known_domain(self) -> None:
        source = source_for_url("https://www.rappler.com/philippines/example")

        self.assertIsNotNone(source)
        self.assertEqual(source.name, "Rappler")

    def test_make_verdict_corrobates_multiple_sources(self) -> None:
        matches = [
            SourceMatch("Rappler", "Title", "https://rappler.com/a", "", 0.2),
            SourceMatch("GMA News Online", "Title", "https://gmanetwork.com/news/a", "", 0.22),
        ]

        verdict, confidence, _ = make_verdict(matches, None)

        self.assertEqual(verdict, "Corroborated")
        self.assertGreaterEqual(confidence, 0.8)

    @patch("nlp_project.verifier.search_media_sources")
    def test_validate_content_returns_report_for_text(self, search_media_sources) -> None:
        search_media_sources.return_value = []

        report = validate_content("A public official announced a new education program in Manila.")

        self.assertEqual(report.input_type, "text")
        self.assertEqual(report.language_mode, "multilingual")
        self.assertEqual(report.verdict, "Unverified")

    @patch("nlp_project.verifier.fetch_url_text")
    @patch("nlp_project.verifier.search_media_sources")
    def test_validate_content_honors_explicit_url_mode(self, search_media_sources, fetch_url_text) -> None:
        search_media_sources.return_value = []
        fetch_url_text.return_value = ("Sample title", "Sample article body with enough context for validation.")

        report = validate_content(
            "rappler.com/philippines/example",
            input_mode="url",
            language_mode="english",
        )

        self.assertEqual(report.input_type, "url")
        self.assertEqual(report.language_mode, "english")
        self.assertEqual(report.extracted_title, "Sample title")

    def test_build_search_queries_supports_filipino_mode(self) -> None:
        queries = build_search_queries(
            "Ang senador ay naghayag ng bagong programa para sa edukasyon sa Maynila.",
            language_mode="filipino",
        )

        self.assertTrue(any("edukasyon" in query for query in queries))
        self.assertTrue(all(" ang " not in f" {query} " for query in queries))


if __name__ == "__main__":
    unittest.main()
