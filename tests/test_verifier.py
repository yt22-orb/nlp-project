import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from nlp_project.sources import source_for_url
from nlp_project.verifier import (
    SourceMatch,
    build_search_query,
    build_search_queries,
    extract_named_terms,
    extract_url_candidate,
    fetch_source_query_items,
    is_probable_standalone_url,
    make_verdict,
    normalize_url,
    parse_published_at,
    recency_signal,
    search_crowdsource_matches,
    validate_content,
    weighted_match_score,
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
            SourceMatch("Rappler", "Title", "https://rappler.com/a", "", 0.2, outlet_id="rappler"),
            SourceMatch("GMA News Online", "Title", "https://gmanetwork.com/news/a", "", 0.22, outlet_id="gma"),
        ]

        verdict, confidence, _ = make_verdict(matches, None)

        self.assertEqual(verdict, "Corroborated")
        self.assertGreaterEqual(confidence, 0.8)

    def test_make_verdict_counts_canonical_outlets(self) -> None:
        matches = [
            SourceMatch(
                "The Philippine Star",
                "Title",
                "https://philstar.com/a",
                "",
                0.24,
                outlet_id="philstar",
            ),
            SourceMatch(
                "Philstar.com",
                "Title",
                "https://philstar.com/b",
                "",
                0.23,
                outlet_id="philstar",
            ),
        ]

        verdict, _, _ = make_verdict(matches, None)

        self.assertEqual(verdict, "Partially corroborated")

    def test_parse_published_at_normalizes_rss_time_to_utc(self) -> None:
        published_at = parse_published_at("Wed, 03 Jun 2026 04:27:13 GMT")

        self.assertIsNotNone(published_at)
        self.assertEqual(
            published_at.isoformat(timespec="seconds"),
            "2026-06-03T04:27:13+00:00",
        )

    def test_recency_signal_boosts_fresh_news_over_stale_news(self) -> None:
        now = datetime(2026, 6, 8, 12, 0, tzinfo=timezone.utc)
        fresh, fresh_age = recency_signal(
            datetime(2026, 6, 8, 11, 45, tzinfo=timezone.utc),
            now=now,
        )
        stale, stale_age = recency_signal(
            datetime(2026, 5, 1, 12, 0, tzinfo=timezone.utc),
            now=now,
        )

        self.assertGreater(fresh, stale)
        self.assertLess(fresh_age, stale_age)

    def test_weighted_match_score_uses_source_and_recency_weights(self) -> None:
        fresh_weighted = weighted_match_score(
            0.2,
            source_weight=1.15,
            speed_weight=1.05,
            recency_score=1.0,
        )
        stale_unweighted = weighted_match_score(
            0.2,
            source_weight=1.0,
            speed_weight=1.0,
            recency_score=0.22,
        )

        self.assertGreater(fresh_weighted, stale_unweighted)

    @patch("nlp_project.verifier.fetch_google_news_items")
    def test_fetch_source_query_items_checks_multiple_recent_windows(self, fetch_google_news_items) -> None:
        fetch_google_news_items.side_effect = [
            [{"link": "https://news.example/a"}],
            [{"link": "https://news.example/a"}, {"link": "https://news.example/b"}],
            [],
            [{"link": "https://news.example/c"}],
        ]

        items = fetch_source_query_items("rappler.com", "health masks")

        self.assertEqual([item["link"] for item in items], [
            "https://news.example/a",
            "https://news.example/b",
            "https://news.example/c",
        ])
        called_urls = [call.args[0] for call in fetch_google_news_items.call_args_list]
        self.assertEqual(len(called_urls), 4)
        self.assertIn("when%3A1d", called_urls[0])
        self.assertIn("when%3A7d", called_urls[1])
        self.assertIn("when%3A30d", called_urls[2])

    @patch("nlp_project.verifier.fetch_url_text")
    @patch("nlp_project.verifier.load_crowdsource_submissions")
    def test_search_crowdsource_matches_uses_recent_trusted_leads(
        self,
        load_crowdsource_submissions,
        fetch_url_text,
    ) -> None:
        load_crowdsource_submissions.return_value = [
            {
                "url": "https://www.rappler.com/philippines/sample",
                "caption": "Masks are still recommended in crowded public places.",
                "note": "Recent health advisory article.",
                "submitted_at": "2026-06-08T11:00:00+00:00",
            }
        ]
        fetch_url_text.return_value = (
            "Masks still recommended",
            "Health experts say masks are still recommended in crowded public places.",
        )

        matches = search_crowdsource_matches(
            ["masks crowded public places"],
            "Masks are still recommended in crowded public places.",
            set(),
        )

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].source, "Rappler")
        self.assertGreater(matches[0].weighted_score, 0)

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

    def test_extract_named_terms_filters_weak_filipino_leaders(self) -> None:
        terms = extract_named_terms("Ang Maynila ay naghahanda para sa Bagong Taon.")

        self.assertNotIn("Ang Maynila", terms)
        self.assertIn("Maynila", terms)


if __name__ == "__main__":
    unittest.main()
