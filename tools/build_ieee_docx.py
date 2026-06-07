from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Philippine_Media_Verifier_IEEE_Documentation.docx"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in {"top": top, "start": start, "bottom": bottom, "end": end}.items():
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_width(table, widths: list[float]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        for idx, width in enumerate(widths):
            cell = row.cells[idx]
            cell.width = Inches(width)
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for idx, header in enumerate(headers):
        hdr[idx].text = header
        set_cell_shading(hdr[idx], "EDEDED")
        for p in hdr[idx].paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(9)
    for row_data in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row_data):
            cells[idx].text = value
            for p in cells[idx].paragraphs:
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(9)
    set_table_width(table, widths)
    doc.add_paragraph()


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.style = f"Heading {level}"
    run = p.add_run(text)
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.color.rgb = RGBColor(0, 0, 0)


def add_para(doc: Document, text: str = "", *, italic: bool = False, bold: bool = False) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.08
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)
    run.italic = italic
    run.bold = bold


def add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
    if not p.runs:
        run = p.add_run(text)
    else:
        p.runs[0].text = text
        run = p.runs[0]
    run.font.name = "Times New Roman"
    run.font.size = Pt(10)


def add_reference(doc: Document, ref: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(ref)
    run.font.name = "Times New Roman"
    run.font.size = Pt(9)


def style_document(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.08

    for name, size, before, after in [
        ("Heading 1", 11, 12, 5),
        ("Heading 2", 10, 8, 4),
        ("Heading 3", 10, 6, 3),
    ]:
        st = styles[name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)


def build() -> None:
    doc = Document()
    style_document(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Philippine Media Web Scraping Verifier")
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(18)
    run.font.color.rgb = RGBColor(0, 0, 0)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("IEEE-Style Project Documentation")
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = meta.add_run("Prepared for: NLP Project | Output: DOCX technical report")
    r.font.name = "Times New Roman"
    r.font.size = Pt(10)

    add_para(
        doc,
        "Abstract--This document presents the architecture, tools, process, limitations, and future work for a local Python system that verifies submitted text, links, and OCR-readable images by searching selected Philippine media sources for related coverage. The system combines lightweight natural language processing, article extraction, Google News RSS search, source-domain filtering, token-overlap similarity scoring, and an explainable reporting interface. The design is intentionally transparent: it produces a media-corroboration signal, not an absolute truth judgment. Classical information retrieval and text-classification literature support the use of term weighting, token normalization, and multinomial Naive Bayes demonstrations, while fact-checking and responsible AI literature motivate human review, explainability, and cautious verdict language.",
        italic=True,
    )
    add_para(
        doc,
        "Index Terms--NLP, web scraping, fact-checking, media verification, TF-IDF, Naive Bayes, OCR, Tesseract, information retrieval, Philippine media.",
        italic=True,
    )

    add_heading(doc, "I. Introduction")
    add_para(
        doc,
        "The Philippine Media Web Scraping Verifier is a local website and command-line application for checking whether a submitted claim, article URL, pasted text, or readable image has related coverage from selected Philippine media outlets. Its purpose is decision support: the user receives a corroboration report with matched sources, similarity scores, snippets, and search links. This differs from automated truth labeling because the system only reports whether configured outlets appear to contain closely related coverage."
    )
    add_para(
        doc,
        "The project also contains educational NLP components: text preprocessing, a pure-Python TF-IDF vectorizer, and a multinomial Naive Bayes classifier. These components reflect established information retrieval and text classification foundations [1]-[4], but the production verifier currently uses transparent token and phrase overlap rather than a trained truthfulness model."
    )

    add_heading(doc, "II. Project Objectives")
    for item in [
        "Accept text, URLs, and OCR-readable images as input.",
        "Extract readable article text from public HTML pages.",
        "Search configured Philippine media domains for corroborating coverage.",
        "Rank possible matches using explainable token and phrase overlap.",
        "Return a clear report with verdict, confidence, matched terms, snippets, and source links.",
        "Keep the implementation small enough for local execution and classroom review.",
    ]:
        add_bullet(doc, item)

    doc.add_page_break()
    add_heading(doc, "III. Tools and Technologies")
    add_table(
        doc,
        ["Tool / Library", "Role in the Project"],
        [
            ["Python 3.10+", "Primary implementation language for CLI, web server, NLP utilities, scraping, OCR integration, and tests."],
            ["argparse", "Defines the tokens, demo, verify, and serve command-line subcommands."],
            ["http.server", "Runs the local web interface and /api/verify endpoint without an external framework."],
            ["urllib.request", "Fetches submitted article URLs and Google News RSS search feeds [7]."],
            ["html.parser.HTMLParser", "Extracts readable text from HTML while skipping non-content tags [6]."],
            ["xml.etree.ElementTree", "Parses Google News RSS XML items."],
            ["ThreadPoolExecutor", "Runs source/query searches concurrently."],
            ["Pillow", "Preprocesses uploaded images by grayscale conversion, autocontrast, and resizing [10]."],
            ["pytesseract / Tesseract", "Extracts text from image uploads using the Tesseract OCR engine [5], [8]."],
            ["unittest", "Validates text processing, vectorization, classifier, and verifier behavior."],
        ],
        [1.7, 4.5],
    )

    add_heading(doc, "IV. System Architecture")
    add_para(
        doc,
        "The system follows a layered architecture. User-facing components are separated from verification logic, and specialized helper modules handle article extraction, OCR, source metadata, preprocessing, vectorization, and classification."
    )
    add_para(
        doc,
        "User input -> CLI or Web UI -> input normalization -> text extraction -> claim/query generation -> media-source RSS search -> similarity scoring -> verdict generation -> JSON or rendered report.",
        bold=True,
    )
    add_table(
        doc,
        ["Layer", "Main Modules", "Responsibility"],
        [
            ["Interface", "cli.py, web_app.py", "Receives user input, starts the local server, renders the browser report, and exposes CLI utilities."],
            ["Extraction", "article_extractor.py, image_ocr.py", "Fetches public HTML pages and extracts OCR text from browser image uploads."],
            ["Verification", "verifier.py, sources.py", "Builds claims and queries, searches configured media sources, computes similarity, and generates reports."],
            ["NLP Demonstration", "text_processing.py, vectorizer.py, classifier.py, pipeline.py", "Provides tokenization, TF-IDF, Naive Bayes, and a small demo classifier."],
            ["Testing", "tests/", "Checks core behavior without depending on live network calls for every test."],
        ],
        [1.2, 1.7, 3.3],
    )

    add_heading(doc, "V. Verification Process")
    add_heading(doc, "A. Input Handling", 2)
    add_para(
        doc,
        "The verifier detects whether content is a URL or plain text. URL input is fetched and parsed; text input is cleaned directly; image input is first converted to text through OCR. If the extracted text is too short, the system asks for more context rather than returning a weak report."
    )
    add_heading(doc, "B. Claim and Query Construction", 2)
    add_para(
        doc,
        "The system splits normalized text into sentence-like claims, keeps claim candidates with at least five words, and builds keyword queries from high-frequency content tokens. It also extracts simple capitalized named terms to produce an entity-style search query. This mirrors classical information retrieval assumptions that content terms and weighted terms are useful retrieval signals [1], [2], and it leaves room for future ranking methods such as BM25 [4]."
    )
    add_heading(doc, "C. Source Search", 2)
    add_para(
        doc,
        "For each configured source and query, the verifier builds a Google News RSS search using a source-domain filter. RSS items are parsed, normalized, deduplicated by URL, and compared with the submitted content. The configured source list is centralized in sources.py so future maintainers can add or remove outlets in one place."
    )
    add_heading(doc, "D. Similarity and Verdict", 2)
    add_para(
        doc,
        "The similarity score combines Jaccard token overlap, coverage of submitted-text terms, and a small phrase-overlap bonus. Matches below 0.09 are discarded; matches at or above 0.20 are treated as strong. Multiple strong matches from distinct sources produce a Corroborated verdict, while one strong source produces Partially corroborated. If no strong matches appear, the report returns Needs review or Unverified depending on whether the submitted source was identified."
    )
    add_para(
        doc,
        "The verdict is deliberately framed as media corroboration. Fact-checking research emphasizes claim detection, evidence retrieval, claim validation, and explanation as separate tasks [11], [12]. This project implements a transparent evidence-retrieval and overlap signal, but does not perform full claim truth assessment."
    )

    add_heading(doc, "VI. Module Summary")
    add_table(
        doc,
        ["Module", "Summary"],
        [
            ["cli.py", "Defines subcommands for tokenization, demo classification, content verification, and web serving."],
            ["web_app.py", "Implements the local HTML interface, text/link/image tabs, and JSON verification API."],
            ["verifier.py", "Coordinates extraction, query building, source searching, similarity scoring, and report serialization."],
            ["article_extractor.py", "Downloads HTML and extracts title/body text with a lightweight parser."],
            ["image_ocr.py", "Decodes uploaded images, improves contrast, enlarges them, and extracts text with Tesseract."],
            ["sources.py", "Stores Philippine media outlet names and domains."],
            ["text_processing.py", "Normalizes text, tokenizes terms, removes stopwords, and builds n-grams."],
            ["vectorizer.py", "Implements sparse TF-IDF feature generation."],
            ["classifier.py", "Implements multinomial Naive Bayes classification."],
            ["pipeline.py", "Builds a small positive/negative sentiment demo pipeline."],
        ],
        [1.5, 4.7],
    )

    add_heading(doc, "VII. Current Limitations")
    for item in [
        "The system depends on live public pages and Google News RSS availability.",
        "The source set is intentionally limited to configured Philippine media outlets.",
        "The similarity score is lexical, so paraphrases, translations, satire, and indirect claims may be missed.",
        "The article extractor may fail on JavaScript-heavy, paywalled, blocked, or unusually structured pages.",
        "OCR quality depends on image resolution, contrast, orientation, language, and font clarity.",
        "Confidence values are heuristic scores, not calibrated statistical probabilities.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "VIII. Ethical and Responsible Use")
    add_para(
        doc,
        "The system should be presented as an assistive tool for preliminary review, not as an automated arbiter of truth. Responsible scraping should account for crawler etiquette and site access expectations such as the Robots Exclusion Protocol [9]. NIST AI RMF guidance also supports risk-aware development, transparency, accountability, and human oversight for AI-enabled systems [14]."
    )
    add_para(
        doc,
        "For high-stakes claims involving elections, health, disaster response, legal matters, or public safety, users should verify against primary sources and qualified human reviewers before sharing or acting on the result."
    )

    add_heading(doc, "IX. Future Work")
    add_heading(doc, "A. Short-Term Improvements", 2)
    for item in [
        "Add tests for article extraction, OCR error paths, and web API requests.",
        "Move source configuration into JSON or TOML.",
        "Add report export from the browser UI.",
        "Improve user-facing messages for network and OCR failures.",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "B. Medium-Term Improvements", 2)
    for item in [
        "Add caching for RSS results and fetched pages.",
        "Group duplicate or syndicated stories so they do not inflate source overlap.",
        "Add date extraction to check whether matched stories refer to the same event.",
        "Support Filipino and mixed-language claim handling.",
    ]:
        add_bullet(doc, item)
    add_heading(doc, "C. Research-Oriented Improvements", 2)
    for item in [
        "Use semantic similarity or sentence embeddings for paraphrase-aware matching.",
        "Add stance detection to distinguish supporting, contradicting, and merely related coverage.",
        "Retrieve primary-source documents such as government releases and public datasets.",
        "Build a human review workflow with relevance and verdict feedback labels.",
    ]:
        add_bullet(doc, item)

    add_heading(doc, "X. Conclusion")
    add_para(
        doc,
        "The Philippine Media Web Scraping Verifier is a compact, explainable NLP and web-scraping project. It demonstrates how local Python tools can combine text extraction, OCR, source-specific search, lexical similarity, and a browser interface to produce useful corroboration reports. Its strongest engineering quality is transparency: users can see the matched sources and terms behind each verdict. Future development should improve semantic matching, multilingual support, primary-source retrieval, test coverage, and human-in-the-loop review."
    )

    doc.add_section(WD_SECTION.NEW_PAGE)
    add_heading(doc, "References")
    references = [
        "[1] G. Salton and C. Buckley, \"Term-weighting approaches in automatic text retrieval,\" Information Processing & Management, vol. 24, no. 5, pp. 513-523, 1988, doi: 10.1016/0306-4573(88)90021-0.",
        "[2] C. D. Manning, P. Raghavan, and H. Schutze, Introduction to Information Retrieval. Cambridge, U.K.: Cambridge University Press, 2008. [Online]. Available: https://nlp.stanford.edu/IR-book/",
        "[3] A. McCallum and K. Nigam, \"A comparison of event models for Naive Bayes text classification,\" in Proc. AAAI Workshop on Learning for Text Categorization, 1998, pp. 41-48.",
        "[4] S. Robertson and H. Zaragoza, \"The probabilistic relevance framework: BM25 and beyond,\" Foundations and Trends in Information Retrieval, vol. 3, no. 4, pp. 333-389, 2009, doi: 10.1561/1500000019.",
        "[5] R. Smith, \"An overview of the Tesseract OCR engine,\" in Proc. 9th Int. Conf. Document Analysis and Recognition (ICDAR), 2007, pp. 629-633, doi: 10.1109/ICDAR.2007.4376991.",
        "[6] Python Software Foundation, \"html.parser -- Simple HTML and XHTML parser,\" Python documentation. [Online]. Available: https://docs.python.org/3/library/html.parser.html",
        "[7] Python Software Foundation, \"urllib.request -- Extensible library for opening URLs,\" Python documentation. [Online]. Available: https://docs.python.org/3/library/urllib.request.html",
        "[8] S. Hoffstaetter and contributors, \"Python-tesseract: A Python wrapper for Google's Tesseract-OCR Engine,\" GitHub. [Online]. Available: https://github.com/madmaze/pytesseract",
        "[9] M. Koster, G. Illyes, H. Zeller, and L. Sassman, \"Robots Exclusion Protocol,\" RFC 9309, Sep. 2022. [Online]. Available: https://www.rfc-editor.org/rfc/rfc9309.html",
        "[10] Python Imaging Library contributors, \"ImageOps module,\" Pillow documentation. [Online]. Available: https://pillow.readthedocs.io/en/stable/reference/ImageOps.html",
        "[11] N. Hassan, F. Arslan, C. Li, and M. Tremayne, \"Toward automated fact-checking: Detecting check-worthy factual claims by ClaimBuster,\" in Proc. 23rd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining, 2017.",
        "[12] Z. Guo, M. Schlichtkrull, and A. Vlachos, \"A survey on automated fact-checking,\" Transactions of the Association for Computational Linguistics, vol. 10, pp. 178-206, 2022, doi: 10.1162/tacl_a_00454.",
        "[13] J. Thorne, A. Vlachos, C. Christodoulopoulos, and A. Mittal, \"FEVER: A large-scale dataset for fact extraction and verification,\" in Proc. NAACL-HLT, 2018, pp. 809-819, doi: 10.18653/v1/N18-1074.",
        "[14] E. Tabassi, Artificial Intelligence Risk Management Framework (AI RMF 1.0), NIST AI 100-1, National Institute of Standards and Technology, 2023, doi: 10.6028/NIST.AI.100-1.",
    ]
    for ref in references:
        add_reference(doc, ref)

    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
