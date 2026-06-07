"""Local web app for validating content against Philippine media coverage."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from nlp_project.image_ocr import extract_text_from_image_data
from nlp_project.sources import PHILIPPINE_MEDIA_SOURCES
from nlp_project.verifier import validate_content

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Philippine Media Web Scraping Verifier</title>
  <style>
    :root {
      color-scheme: light;
      --ink: #111827;
      --muted: #586174;
      --line: #d7ddea;
      --surface: #f7f8fb;
      --panel: #ffffff;
      --blue: #0f4cbd;
      --red: #b42318;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: var(--surface);
      color: var(--ink);
    }
    header {
      border-bottom: 1px solid var(--line);
      background: var(--panel);
      padding: 18px 24px;
    }
    header h1 {
      margin: 0;
      font-size: 22px;
      line-height: 1.2;
    }
    header p {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.4;
    }
    main {
      width: min(1180px, calc(100vw - 32px));
      margin: 20px auto;
      display: grid;
      grid-template-columns: minmax(0, 1fr) 360px;
      gap: 18px;
    }
    section, aside {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
    }
    .workspace { padding: 18px; }
    .controls {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }
    .tabs {
      display: inline-flex;
      border: 1px solid var(--line);
      border-radius: 7px;
      overflow: hidden;
    }
    .tab {
      border: 0;
      background: #fff;
      padding: 10px 14px;
      font-weight: 700;
      cursor: pointer;
    }
    .tab.active {
      background: #eaf1ff;
      color: var(--blue);
    }
    textarea, input {
      width: 100%;
      border: 1px solid #c8cfdd;
      border-radius: 7px;
      padding: 12px;
      font: inherit;
      resize: vertical;
    }
    textarea {
      min-height: 220px;
      line-height: 1.45;
    }
    input { min-height: 46px; }
    .hidden { display: none; }
    .actions {
      display: flex;
      align-items: center;
      gap: 10px;
      margin-top: 12px;
      flex-wrap: wrap;
    }
    .field-group {
      margin-top: 12px;
    }
    .field-group label {
      display: block;
      margin-bottom: 6px;
      font-size: 14px;
      font-weight: 700;
    }
    select {
      width: 100%;
      border: 1px solid #c8cfdd;
      border-radius: 7px;
      padding: 12px;
      font: inherit;
      background: #fff;
    }
    button.primary {
      border: 0;
      border-radius: 7px;
      padding: 12px 16px;
      background: var(--blue);
      color: white;
      font-weight: 700;
      cursor: pointer;
    }
    button.primary:disabled {
      opacity: .65;
      cursor: wait;
    }
    .status { color: var(--muted); font-size: 14px; }
    .steps {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
      margin-bottom: 14px;
    }
    .step {
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 10px;
      font-size: 13px;
      color: var(--muted);
      background: #fbfcff;
    }
    .step strong {
      display: block;
      color: var(--ink);
      font-size: 14px;
      margin-bottom: 3px;
    }
    .report {
      margin-top: 18px;
      border-top: 1px solid var(--line);
      padding-top: 18px;
    }
    .verdict {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      align-items: center;
      padding: 14px;
      border-radius: 8px;
      background: #eef4ff;
      border: 1px solid #c6d7ff;
    }
    .verdict h2 { margin: 0 0 4px; font-size: 20px; }
    .verdict p { margin: 0; color: var(--muted); line-height: 1.4; }
    .score {
      font-size: 28px;
      font-weight: 800;
      color: var(--blue);
    }
    .matches {
      display: grid;
      gap: 10px;
      margin-top: 14px;
    }
    .match {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
    }
    .match a {
      color: var(--blue);
      font-weight: 700;
      text-decoration: none;
    }
    .meta {
      margin-top: 6px;
      color: var(--muted);
      font-size: 13px;
    }
    aside { padding: 16px; }
    aside h2 {
      margin: 0 0 10px;
      font-size: 16px;
    }
    .source-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: 8px;
    }
    .source-list li {
      border: 1px solid var(--line);
      border-radius: 7px;
      padding: 10px;
      font-size: 14px;
    }
    .error {
      margin-top: 12px;
      color: var(--red);
      font-weight: 700;
    }
    @media (max-width: 860px) {
      main { grid-template-columns: 1fr; }
      .verdict { grid-template-columns: 1fr; }
      .steps { grid-template-columns: 1fr 1fr; }
    }
    @media (max-width: 520px) {
      .steps { grid-template-columns: 1fr; }
      .controls { align-items: flex-start; flex-direction: column; }
    }
  </style>
</head>
<body>
  <header>
    <h1>Philippine Media Web Scraping Verifier</h1>
    <p>Submit a link or pasted text, then compare it with coverage from selected Philippine media and fact-checking sources. English, Filipino, and mixed text are supported.</p>
  </header>
  <main>
    <section class="workspace">
      <div class="steps" aria-label="Verification flow">
        <div class="step"><strong>Upload</strong>Link, text, or image</div>
        <div class="step"><strong>Scrape</strong>Article and source coverage</div>
        <div class="step"><strong>Compare</strong>Similarity and outlet overlap</div>
        <div class="step"><strong>Report</strong>Verdict with references</div>
      </div>
      <div class="controls">
        <div class="tabs" role="tablist">
          <button class="tab active" id="textTab" type="button">Text</button>
          <button class="tab" id="urlTab" type="button">Link</button>
          <button class="tab" id="imageTab" type="button">Image</button>
        </div>
        <span class="status" id="modeLabel">Paste content to validate</span>
      </div>
      <textarea id="textInput" placeholder="Paste a claim, post, transcript, or article text here..."></textarea>
      <input id="urlInput" class="hidden" type="text" inputmode="url" placeholder="example.com/news/article or https://example.com/news/article">
      <input id="imageInput" class="hidden" type="file" accept="image/png,image/jpeg,image/webp">
      <div class="field-group">
        <label for="languageMode">Text language mode</label>
        <select id="languageMode">
          <option value="multilingual">English + Filipino</option>
          <option value="english">English only</option>
          <option value="filipino">Filipino only</option>
        </select>
      </div>
      <div class="actions">
        <button class="primary" id="verifyBtn" type="button">Verify Content</button>
        <span class="status" id="status"></span>
      </div>
      <div class="error" id="error"></div>
      <div class="report" id="report"></div>
    </section>
    <aside>
      <h2>Scraped Media Sources</h2>
      <ul class="source-list">__SOURCES__</ul>
    </aside>
  </main>
  <script>
    const textTab = document.getElementById('textTab');
    const urlTab = document.getElementById('urlTab');
    const imageTab = document.getElementById('imageTab');
    const textInput = document.getElementById('textInput');
    const urlInput = document.getElementById('urlInput');
    const imageInput = document.getElementById('imageInput');
    const languageMode = document.getElementById('languageMode');
    const verifyBtn = document.getElementById('verifyBtn');
    const statusEl = document.getElementById('status');
    const errorEl = document.getElementById('error');
    const reportEl = document.getElementById('report');
    const modeLabel = document.getElementById('modeLabel');
    let mode = 'text';

    function setMode(nextMode) {
      mode = nextMode;
      textTab.classList.toggle('active', mode === 'text');
      urlTab.classList.toggle('active', mode === 'url');
      imageTab.classList.toggle('active', mode === 'image');
      textInput.classList.toggle('hidden', mode !== 'text');
      urlInput.classList.toggle('hidden', mode !== 'url');
      imageInput.classList.toggle('hidden', mode !== 'image');
      if (mode === 'text') modeLabel.textContent = 'Paste content to validate';
      if (mode === 'url') modeLabel.textContent = 'Submit a link to validate';
      if (mode === 'image') modeLabel.textContent = 'Upload an image with readable claim text';
    }

    textTab.addEventListener('click', () => setMode('text'));
    urlTab.addEventListener('click', () => setMode('url'));
    imageTab.addEventListener('click', () => setMode('image'));

    verifyBtn.addEventListener('click', async () => {
      const content = mode === 'text' ? textInput.value : normalizeUrlInput(urlInput.value);
      errorEl.textContent = '';
      reportEl.innerHTML = '';
      statusEl.textContent = mode === 'image'
        ? 'Reading image text, then scraping Philippine media coverage...'
        : 'Analyzing claim and scraping Philippine media coverage...';
      verifyBtn.disabled = true;
      try {
        const payload = { content, inputMode: mode, languageMode: languageMode.value };
        if (mode === 'image') {
          payload.imageData = await readSelectedImage();
          payload.content = '';
          payload.inputMode = 'text';
        }
        const response = await fetch('/api/verify', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Verification failed.');
        renderReport(data);
        statusEl.textContent = 'Report ready';
      } catch (error) {
        errorEl.textContent = error.message;
        statusEl.textContent = '';
      } finally {
        verifyBtn.disabled = false;
      }
    });

    function renderReport(data) {
      const percent = Math.round(data.confidence * 100);
      const claims = data.claims && data.claims.length
        ? `<div class="match"><strong>Detected claim</strong><div class="meta">${escapeHtml(data.claims[0])}</div></div>`
        : '';
      const languageMeta = data.language_mode
        ? `<div class="match"><strong>Language mode</strong><div class="meta">${escapeHtml(describeLanguageMode(data.language_mode))}</div></div>`
        : '';
      const matches = data.matches.length
        ? data.matches.map(match => `
          <div class="match">
            <a href="${escapeHtml(match.url)}" target="_blank" rel="noreferrer">${escapeHtml(match.title)}</a>
            <div class="meta">${escapeHtml(match.source)} · similarity ${Math.round(match.similarity * 100)}% · ${escapeHtml(match.published || 'date unavailable')}</div>
            <div class="meta">Matched terms: ${escapeHtml((match.matched_terms || []).join(', ') || 'none')}</div>
            <div class="meta">${escapeHtml(match.snippet || '')}</div>
            <div class="meta"><a href="${escapeHtml(match.source_search_url || match.url)}" target="_blank" rel="noreferrer">Search this source</a></div>
          </div>`).join('')
        : '<p class="status">No strong matching coverage found in the configured source set.</p>';
      reportEl.innerHTML = `
        <div class="verdict">
          <div>
            <h2>${escapeHtml(data.verdict)}</h2>
            <p>${escapeHtml(data.summary)}</p>
          </div>
          <div class="score">${percent}%</div>
        </div>
        <div class="matches">${languageMeta}${claims}${matches}</div>`;
    }

    function readSelectedImage() {
      const file = imageInput.files && imageInput.files[0];
      if (!file) throw new Error('Choose an image first.');
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.addEventListener('load', () => resolve(reader.result));
        reader.addEventListener('error', () => reject(new Error('Could not read the selected image.')));
        reader.readAsDataURL(file);
      });
    }

    function normalizeUrlInput(value) {
      if (mode !== 'url') return value;
      const trimmed = value.trim();
      if (!trimmed) return trimmed;
      if (/^https?:\\/\\//i.test(trimmed)) return trimmed;
      return `https://${trimmed}`;
    }

    function describeLanguageMode(value) {
      if (value === 'english') return 'English only';
      if (value === 'filipino') return 'Filipino only';
      return 'English + Filipino';
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#039;');
    }
  </script>
</body>
</html>"""


class VerifyHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in {"/", "/index.html"}:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        sources_html = "".join(
            f"<li><strong>{source.name}</strong><br>{source.domain}</li>"
            for source in PHILIPPINE_MEDIA_SOURCES
        )
        self.respond_html(PAGE.replace("__SOURCES__", sources_html))

    def do_POST(self) -> None:
        if self.path != "/api/verify":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            size = int(self.headers.get("content-length", "0"))
            if size > 10_000_000:
                self.respond_json({"error": "Request is too large."}, status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            payload = json.loads(self.rfile.read(size) or b"{}")
            content = str(payload.get("content", ""))
            input_mode = str(payload.get("inputMode", "")).strip().lower()
            language_mode = str(payload.get("languageMode", "multilingual")).strip().lower()
            image_data = payload.get("imageData")
            if image_data:
                content = extract_text_from_image_data(str(image_data))
            report = validate_content(content, input_mode=input_mode, language_mode=language_mode)
            self.respond_json(report.to_dict())
        except Exception as exc:
            self.respond_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def respond_html(self, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond_json(self, payload: dict[str, object], *, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), VerifyHandler)
    print(f"Verification app running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
