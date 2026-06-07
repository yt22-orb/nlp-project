# Philippine Media Web Scraping Verifier Documentation

## 1. Project Overview

The Philippine Media Web Scraping Verifier is a local Python application for checking whether a submitted claim, article link, pasted text, or OCR-readable image has related coverage from selected Philippine media and fact-checking sources. The system does not determine truth in an absolute sense. Instead, it produces a media-corroboration signal by searching configured Philippine outlets, comparing retrieved headlines and snippets against the submitted content, and returning a validation report with confidence, matched terms, source links, and a summary verdict.

The project contains two related NLP areas:

1. The main verification workflow, which extracts claim text, builds search queries, scrapes Google News RSS results scoped to Philippine media domains, computes text overlap, and reports corroboration.
2. A compact educational NLP pipeline, which demonstrates preprocessing, TF-IDF feature extraction, and multinomial Naive Bayes classification.

The application can be used through a command-line interface or through a local web interface served by Python's built-in HTTP server.

## 2. Goals and Scope

The project is designed to:

- Accept text, links, or uploaded images as verification input.
- Extract readable text from URLs and OCR-readable images.
- Search selected Philippine media outlets for related coverage.
- Compare source coverage with the submitted text using token overlap and phrase matching.
- Return an explainable report rather than a black-box judgment.
- Keep the implementation lightweight, readable, and easy to run locally.
- Provide unit-tested NLP building blocks that can be reused or extended.

The project is not designed to:

- Replace professional fact-checking or editorial review.
- Prove that a claim is true or false.
- Exhaustively search the entire web.
- Handle every paywalled, JavaScript-rendered, or dynamically loaded article.
- Perform advanced semantic entailment, stance detection, or misinformation classification.

## 3. Technology and Tools Used

### 3.1 Programming Language

- Python 3.10 or newer

Python is used for all backend logic, command-line utilities, the local web server, text extraction, OCR integration, verification, and tests.

### 3.2 Python Standard Library Tools

The project intentionally relies heavily on the Python standard library:

- `argparse`: Builds the command-line interface and subcommands.
- `base64` and `binascii`: Decode browser image uploads for OCR processing.
- `collections.Counter` and `collections.defaultdict`: Count tokens, document frequencies, label frequencies, and feature totals.
- `concurrent.futures.ThreadPoolExecutor`: Searches multiple source/query combinations concurrently.
- `dataclasses`: Defines structured report objects such as `SourceMatch` and `ValidationReport`.
- `datetime`: Generates UTC timestamps for validation reports.
- `html.parser.HTMLParser`: Extracts readable text from HTML and strips HTML from search snippets.
- `http.server.BaseHTTPRequestHandler` and `ThreadingHTTPServer`: Serve the local web application and API.
- `json`: Encodes and decodes API payloads and CLI verification output.
- `math`: Computes inverse document frequency and Naive Bayes log probabilities.
- `pathlib.Path` and `tempfile`: Manage temporary image files during OCR.
- `re`: Handles tokenization, URL detection, text cleanup, sentence splitting, and named-term extraction.
- `urllib.request`, `urllib.parse`, and `urllib.error`: Fetch pages, Google News RSS feeds, normalize URLs, build query strings, and handle network errors.
- `unittest` and `unittest.mock`: Test the core NLP and verifier behavior.
- `xml.etree.ElementTree`: Parses Google News RSS XML responses.

### 3.3 External Dependencies

The declared package dependencies are:

- `Pillow>=12.2.0`: Opens, preprocesses, and normalizes uploaded images before OCR.
- `pytesseract>=0.3.13`: Python wrapper for Tesseract OCR.

The image workflow also requires the Tesseract binary to be installed on the host machine. `pytesseract` calls the external OCR engine; the Python package alone is not enough.

### 3.4 External Services and Data Sources

The verifier uses:

- Google News RSS search feeds, queried with `site:` filters for each configured media domain.
- Public pages from submitted URLs.
- Public search result metadata, including article titles, links, publication dates, and snippets.

The configured Philippine media and fact-checking sources are defined in `nlp_project/sources.py`:

- GMA News
- ABS-CBN News
- ANC
- Philippine Daily Inquirer
- INQUIRER.net
- Rappler
- Philippine Center for Investigative Journalism
- VERA Files
- Manila Bulletin
- The Philippine Star
- Philstar.com

### 3.5 Development and Testing Tools

- Editable package installation through `pip install -e .`
- Python `unittest` test runner
- `pyproject.toml` with setuptools build configuration
- Local CLI entry point: `nlp-project = nlp_project.cli:main`

## 4. Repository Structure

```text
.
├── README.md
├── PROJECT_DOCUMENTATION.md
├── pyproject.toml
├── nlp_project/
│   ├── __init__.py
│   ├── article_extractor.py
│   ├── classifier.py
│   ├── cli.py
│   ├── image_ocr.py
│   ├── pipeline.py
│   ├── sources.py
│   ├── text_processing.py
│   ├── vectorizer.py
│   ├── verifier.py
│   └── web_app.py
└── tests/
    ├── __init__.py
    ├── test_classifier.py
    ├── test_text_processing.py
    ├── test_vectorizer.py
    └── test_verifier.py
```

## 5. System Architecture

The project uses a simple layered architecture:

```text
User
  |
  |-- CLI command --------------------------.
  |                                         |
  |-- Browser web UI --> local HTTP API ----+--> Input normalization
                                                |
                                                v
                                         Content extraction
                                   text / URL HTML / image OCR
                                                |
                                                v
                                         Claim/query builder
                                                |
                                                v
                                  Google News RSS source search
                                                |
                                                v
                                  Similarity scoring and ranking
                                                |
                                                v
                                  Verdict and report generation
                                                |
                                                v
                                 JSON response / rendered web report
```

The core verifier is centered in `nlp_project/verifier.py`. Both the CLI and web app call the same `validate_content()` function, which keeps the business logic shared and consistent.

## 6. Main Runtime Process

### 6.1 Text Input Process

When the user submits pasted text:

1. The CLI or web app receives the raw text.
2. `validate_content()` trims the text and identifies the input type as `text`.
3. `clean_text()` collapses whitespace and prepares the text for analysis.
4. The verifier checks that there is enough text to analyze.
5. `extract_claims()` splits the text into sentence-like claim candidates.
6. `build_search_queries()` creates keyword and entity-based queries.
7. `search_media_sources()` searches configured media sources through Google News RSS.
8. Search results are normalized, deduplicated, and compared with the submitted text.
9. `make_verdict()` turns match quality and source overlap into a verdict.
10. A `ValidationReport` is returned as structured data.

### 6.2 URL Input Process

When the user submits a URL:

1. `validate_content()` detects the URL using a regular expression.
2. `source_for_url()` checks whether the submitted URL belongs to a configured source.
3. `fetch_url_text()` downloads the page with a browser-like user agent.
4. `ArticleHTMLParser` extracts the page title and readable text while skipping scripts, styles, navigation, footers, SVGs, and noscript content.
5. The extracted title and article body are combined into query text.
6. The same claim extraction, query generation, source search, similarity scoring, and report generation steps are applied.

### 6.3 Image Input Process

When the user uploads an image in the web UI:

1. The browser converts the selected image into a data URL.
2. The web API receives the data URL in the `imageData` field.
3. `extract_text_from_image_data()` decodes the base64 image data.
4. The image is written to a temporary file.
5. Pillow opens the image.
6. The image is converted to grayscale, autocontrasted, and resized to improve OCR readability.
7. `pytesseract.image_to_string()` extracts text from the image.
8. The temporary image file is deleted.
9. The extracted text is passed into the same `validate_content()` verifier pipeline used for normal text.

If OCR dependencies are missing, the system returns a clear runtime error explaining that Pillow, pytesseract, and the Tesseract binary are required.

## 7. Verification Logic

### 7.1 Claim Extraction

`extract_claims()` normalizes input text and splits it into candidate claims using punctuation and newlines. Sentences with at least five words are treated as claim candidates. The verifier uses up to five claims, with the first few claims prioritized when building search queries.

This approach is simple and transparent. It works best when submitted text contains clear sentence boundaries and enough descriptive terms.

### 7.2 Search Query Generation

`build_search_queries()` creates up to four search queries:

- Up to three claim-level keyword queries.
- One overall keyword query from the full text.
- One entity-style query from capitalized named terms, when available.

`keyword_query()` tokenizes text with `preprocess()`, removes short tokens and digits, counts term frequency, and ranks terms by frequency, length, and alphabetical order. The query builder favors repeated content words because they are likely to represent the central subject of the claim.

### 7.3 Source Search

`search_media_sources()` creates a job for each configured source and query pair. Each job calls `fetch_source_query_items()`, which builds a Google News RSS search query in this format:

```text
<query terms> site:<source search domain>
```

The verifier fetches RSS items, parses XML, and examines the top results per source/query combination. A thread pool allows multiple media-source searches to happen concurrently.

### 7.4 Similarity Scoring

The verifier compares the submitted text with each candidate search result using `claim_similarity()`.

The score combines:

- Jaccard overlap between token sets.
- Coverage of submitted-text tokens by result tokens.
- A phrase-overlap bonus for shared 2-, 3-, or 4-token phrases.

The formula is:

```text
score = (jaccard * 0.55) + (coverage * 0.35) + phrase_bonus
```

The score is capped at `1.0`. Matches below `0.09` are ignored. Matches at or above `0.2` are treated as strong matches by the verdict engine.

### 7.5 Verdict Generation

`make_verdict()` produces four possible verdict states:

- `Corroborated`: At least two distinct configured sources have strong related matches.
- `Partially corroborated`: At least one configured source has a strong related match.
- `Needs review`: The submitted content source was identified, but corroborating configured-source coverage is limited.
- `Unverified`: No strong matching coverage was found.

The confidence value is not a statistical probability. It is a heuristic confidence score based on source overlap and match strength.

## 8. Module Responsibilities

### 8.1 `nlp_project/cli.py`

Defines the command-line interface. It supports:

- `tokens`: Tokenizes and preprocesses text.
- `demo`: Runs the demo sentiment classifier.
- `verify`: Validates a URL or text claim and prints JSON.
- `serve`: Starts the local web application.

### 8.2 `nlp_project/web_app.py`

Implements the local browser interface and JSON API. It provides:

- A single-page HTML/CSS/JavaScript interface.
- Tabs for text, link, and image input.
- `GET /` and `GET /index.html` for the web page.
- `POST /api/verify` for JSON verification requests.
- Rendering of verdicts, confidence scores, matched terms, snippets, and source links.

### 8.3 `nlp_project/verifier.py`

Contains the central verification engine. It handles:

- Input type detection.
- URL article extraction coordination.
- Claim extraction.
- Search query construction.
- Google News RSS fetching and parsing.
- Similarity scoring.
- Source match ranking.
- Verdict and confidence generation.
- Structured report serialization.

### 8.4 `nlp_project/article_extractor.py`

Fetches and extracts readable article text from public HTML pages. It uses a custom `HTMLParser` to collect title text and readable content while skipping common non-content tags.

### 8.5 `nlp_project/image_ocr.py`

Provides optional OCR support for image uploads. It decodes browser data URLs, preprocesses images with Pillow, extracts text with Tesseract through pytesseract, and cleans up temporary files.

### 8.6 `nlp_project/sources.py`

Defines trusted Philippine media source metadata and source-domain matching helpers. This file is the main place to add, remove, or adjust the outlet list.

### 8.7 `nlp_project/text_processing.py`

Provides reusable text normalization, tokenization, stopword removal, preprocessing, and n-gram helpers.

### 8.8 `nlp_project/vectorizer.py`

Implements a pure-Python TF-IDF vectorizer. It builds a vocabulary from documents, computes smoothed inverse document frequency, and transforms documents into sparse feature dictionaries.

### 8.9 `nlp_project/classifier.py`

Implements a compact multinomial Naive Bayes classifier for sparse text features. It supports fitting label distributions, computing smoothed feature log probabilities, predicting one document, predicting batches, and returning class log scores.

### 8.10 `nlp_project/pipeline.py`

Combines the TF-IDF vectorizer and Naive Bayes classifier into a small demo classification pipeline trained on built-in positive and negative sample sentences.

## 9. Data Models

### 9.1 `MediaSource`

Defined in `sources.py`.

Fields:

- `name`: Human-readable outlet name.
- `domain`: Main domain used for submitted-source detection.
- `search_domain`: Domain or path used in scoped Google News searches.

### 9.2 `SourceMatch`

Defined in `verifier.py`.

Fields:

- `source`: Name of the matched outlet.
- `title`: Search result title.
- `url`: Normalized result URL.
- `published`: Publication date from RSS metadata.
- `similarity`: Rounded similarity score.
- `snippet`: Search result snippet with HTML stripped.
- `matched_terms`: Top overlapping terms.
- `query`: Search query that produced the match.
- `source_search_url`: Fallback Google search URL scoped to the source.

### 9.3 `ValidationReport`

Defined in `verifier.py`.

Fields:

- `input_type`: `text` or `url`.
- `submitted_source`: Detected source name or submitted URL host.
- `extracted_title`: Page title when URL extraction is used.
- `analyzed_text`: Truncated analyzed text for report display.
- `verdict`: Human-readable result.
- `confidence`: Heuristic confidence score.
- `summary`: Explanation of the verdict.
- `claims`: Extracted claim candidates.
- `search_queries`: Queries sent to source search.
- `matches`: Ranked source matches.
- `checked_sources`: Names of all configured sources.
- `generated_at`: UTC ISO timestamp.

## 10. User Interfaces

### 10.1 CLI

Install and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Tokenize text:

```bash
python -m nlp_project.cli tokens "The Senate hearing discussed education budget reforms."
```

Run the demo classifier:

```bash
python -m nlp_project.cli demo "Helpful support and excellent results"
```

Verify text or a URL:

```bash
python -m nlp_project.cli verify "A public official announced a new education program in Manila."
```

Start the local web app:

```bash
python -m nlp_project.cli serve
```

Then open:

```text
http://127.0.0.1:8000
```

### 10.2 Web Application

The web app provides three input modes:

- Text: Paste a claim, post, transcript, or article body.
- Link: Submit a URL to scrape and verify.
- Image: Upload an image with readable claim text.

The output report includes:

- Verdict label.
- Confidence percentage.
- Summary explanation.
- First detected claim.
- Matched articles.
- Source names.
- Similarity scores.
- Publication dates when available.
- Matched terms.
- Snippets.
- Links to original or search-result pages.

## 11. Testing Strategy

The project uses unit tests for core logic:

- `tests/test_text_processing.py`: Verifies tokenization, stopword removal, and n-gram error handling.
- `tests/test_vectorizer.py`: Verifies TF-IDF vocabulary creation, sparse output, and fit-before-transform validation.
- `tests/test_classifier.py`: Verifies the demo classifier predicts positive and negative sample text.
- `tests/test_verifier.py`: Verifies query generation, named-term query inclusion, Google News URL normalization, source-domain matching, verdict generation, and report creation for text.

Run all tests with:

```bash
python -m unittest
```

The tests intentionally mock network-dependent verification behavior where needed. This keeps tests fast and stable while still checking the core report path.

## 12. Reliability and Limitations

### 12.1 Network Dependence

Verification depends on live public web resources and Google News RSS availability. Results may vary because search indexes, RSS feeds, article pages, and public snippets can change.

### 12.2 Search Coverage

The system only searches configured Philippine media domains. A claim may be true or widely covered outside this source set but still return `Unverified` if the configured outlets do not have matching coverage.

### 12.3 Similarity Heuristic

The similarity score is based on token overlap and phrase overlap, not deep semantic understanding. It may miss paraphrases, translations, sarcasm, indirect references, or claims that require domain knowledge.

### 12.4 HTML Extraction

The article extractor uses a lightweight parser. It may struggle with pages that require JavaScript rendering, block scraping, use unusual markup, or place article text in scripts or dynamic components.

### 12.5 OCR Accuracy

OCR quality depends on image resolution, contrast, font style, orientation, compression, and language. Low-quality screenshots can produce incomplete or incorrect extracted text.

### 12.6 Verdict Interpretation

The verdict should be interpreted as a corroboration signal:

- `Corroborated` means multiple configured sources appear to have closely related coverage.
- It does not mean every detail in the submitted claim is accurate.
- `Unverified` means the system did not find strong matching configured-source coverage.
- It does not prove that the claim is false.

## 13. Security and Privacy Considerations

- Submitted text, URLs, and OCR results are processed locally by the running Python app.
- URL and media searches send requests to public websites and Google News RSS.
- Image OCR creates a temporary local image file and deletes it after processing.
- The local web server is bound to `127.0.0.1` by default, which limits access to the local machine unless the user changes the host.
- The app does not implement authentication because it is intended as a local development tool.

If deployed beyond local use, the project should add request size limits, upload validation, rate limiting, logging policy, authentication, HTTPS termination, and stronger error handling.

## 14. Extension Guide

### 14.1 Adding a Media Source

Add a new `MediaSource` entry in `nlp_project/sources.py`:

```python
MediaSource("Example News", "example.com", "example.com/news")
```

Use:

- `domain` for matching submitted URLs.
- `search_domain` for scoped Google News searches.

### 14.2 Adjusting Verdict Sensitivity

The main thresholds are in `verifier.py`:

- Candidate matches are kept when similarity is at least `0.09`.
- Strong matches are counted when similarity is at least `0.2`.
- Two or more distinct strong-match sources produce `Corroborated`.

Changing these thresholds affects false positives and false negatives. Lower thresholds increase recall but may admit weaker matches. Higher thresholds improve precision but may miss related articles.

### 14.3 Improving Search Queries

Potential improvements include:

- Named entity recognition.
- Better phrase extraction.
- Date-aware query generation.
- Query expansion with synonyms.
- Separate query strategies for people, places, institutions, numbers, and events.

### 14.4 Improving Similarity Scoring

The current method can be replaced or supplemented with:

- Cosine similarity over TF-IDF vectors.
- Sentence embeddings.
- Cross-encoder relevance scoring.
- Claim-to-article stance detection.
- Exact quote matching for direct claims.
- Temporal consistency checks for event dates.

## 15. Future Work

### 15.1 Short-Term Improvements

- Add tests for `article_extractor.py`, especially HTML parsing and error paths.
- Add tests for `image_ocr.py` with mocked Pillow and pytesseract behavior.
- Add tests for `web_app.py` API request handling.
- Expose source configuration through a JSON or TOML file instead of editing Python code.
- Add request timeout and retry settings as user-configurable options.
- Improve error messages in the web UI for network failures and OCR failures.
- Store report exports as JSON or Markdown from the web UI.

### 15.2 Medium-Term Improvements

- Add a persistent cache for RSS results and fetched article pages.
- Add a richer source quality model with source category, reliability notes, and fact-checking status.
- Add language handling for Filipino, Cebuano, and mixed English-Filipino text.
- Add semantic similarity models for paraphrase detection.
- Add date extraction to compare whether source coverage refers to the same event.
- Add duplicate-source grouping so syndicated or mirrored content does not inflate corroboration.
- Add a batch-verification mode for CSV files or multiple claims.
- Add a deployment-ready web framework such as FastAPI if the project moves beyond local use.

### 15.3 Long-Term Research Directions

- Build a claim decomposition module that separates who, what, when, where, and evidence.
- Implement stance detection to distinguish supporting, contradicting, and merely related coverage.
- Incorporate primary-source lookup for government releases, court documents, public datasets, and official advisories.
- Add citation-backed explainability, showing exactly which parts of source articles overlap with each claim.
- Develop a human review workflow where users can mark system results as relevant, irrelevant, supporting, or contradicting.
- Train or fine-tune a Philippine media relevance model using locally curated verification examples.
- Add multilingual OCR and translation-assisted matching for screenshots and posts in Philippine languages.

## 16. Academic and Ethical Notes

The project should be framed as decision support, not automated truth arbitration. A responsible verification workflow should include:

- Source triangulation across independent outlets.
- Primary-source checking where possible.
- Awareness of publication timing and article updates.
- Human review for high-stakes claims.
- Clear communication that confidence scores are heuristic.

This is especially important for political, medical, legal, disaster, and public-safety claims, where incorrect verification can cause harm.

## 17. Summary

The Philippine Media Web Scraping Verifier is a lightweight, local, explainable NLP and web-scraping project. Its main contribution is a practical corroboration workflow: it accepts user-submitted content, extracts or OCRs text, searches selected Philippine media sources, scores related coverage, and returns a structured validation report.

The architecture is intentionally simple and modular. `cli.py` and `web_app.py` handle user interaction; `verifier.py` handles the main workflow; `article_extractor.py`, `image_ocr.py`, and `sources.py` provide specialized support; and the reusable NLP components in `text_processing.py`, `vectorizer.py`, `classifier.py`, and `pipeline.py` demonstrate foundational text-processing and classification techniques.

Future development should focus on stronger tests, more robust extraction, configurable source management, semantic matching, multilingual support, and human-in-the-loop review.
