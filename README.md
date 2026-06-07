# Philippine Media Web Scraping Verifier

A local website and CLI that validate links, pasted text, or OCR-readable image text by web scraping article content and checking for corroborating coverage from selected Philippine media outlets.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m nlp_project.cli serve
```

Open:

```text
http://127.0.0.1:8000
```

You can paste text, submit a URL, or upload an image with readable text. The website extracts claim text, searches and scrapes configured Philippine media coverage through Google News RSS and source domains, compares matching coverage, and generates a validation report. The web UI also includes English-only, Filipino-only, and bilingual English + Filipino text modes.

## CLI Verification

```bash
python -m nlp_project.cli verify "Paste a claim or article text here"
python -m unittest
```

## What Is Included

- Link or text submission
- English, Filipino, or bilingual text handling
- Image upload path for OCR-based text extraction
- URL article-text extraction through web scraping
- Philippine media source scraping/search through Google News RSS scoped by outlet domain
- Multi-query claim analysis with matched terms, snippets, and fallback source-search links
- Source list management in `nlp_project/sources.py`
- Text normalization, tokenization, stopword removal, and n-gram helpers
- A compact TF-IDF vectorizer implemented in pure Python
- A multinomial Naive Bayes classifier for text labels
- Unit tests for the core NLP behavior

## Configured Media Sources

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

## Project Structure

```text
nlp_project/
  __init__.py
  article_extractor.py
  classifier.py
  cli.py
  pipeline.py
  sources.py
  text_processing.py
  verifier.py
  vectorizer.py
  web_app.py
tests/
  test_classifier.py
  test_text_processing.py
  test_verifier.py
  test_vectorizer.py
```

## Full Documentation

See [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md) for the complete project documentation, including tools used, verification process, architecture, module responsibilities, limitations, and future work.

## Important Note

The report is a media-corroboration signal. It checks whether configured outlets have closely related coverage; it does not replace editorial review, primary-source checking, or expert fact-checking.

Image recognition requires OCR dependencies. Install Pillow, pytesseract, and the tesseract binary before using image uploads.
