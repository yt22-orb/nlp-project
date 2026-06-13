"""Build a static GitHub Pages preview for Chika Check."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from nlp_project.web_app import ICONS_DIR, MEDIA_LOGOS_DIR, render_page


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "_site"

STATIC_PREVIEW_SCRIPT = """
  <script>
    (() => {
      const previewMessage = 'GitHub Pages preview only. Run the Python server locally for live scraping and verification.';
      const status = document.getElementById('status');
      const error = document.getElementById('error');
      const verifyBtn = document.getElementById('verifyBtn');
      const leadSubmit = document.getElementById('leadSubmit');
      const leadStatus = document.getElementById('leadStatus');
      if (verifyBtn) {
        verifyBtn.addEventListener('click', (event) => {
          event.preventDefault();
          event.stopImmediatePropagation();
          if (status) status.textContent = previewMessage;
          if (error) error.textContent = 'The hosted page is static, so the verifier API is available only when the local app is running.';
        }, true);
      }
      if (leadSubmit) {
        leadSubmit.addEventListener('click', (event) => {
          event.preventDefault();
          event.stopImmediatePropagation();
          if (leadStatus) leadStatus.textContent = previewMessage;
        }, true);
      }
    })();
  </script>
"""


def main() -> None:
    output_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_OUTPUT_DIR
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    copy_assets(output_dir)
    write_page(output_dir / "index.html", render_static_page("verify", asset_prefix="", home_href="./", about_href="about/"))
    about_dir = output_dir / "about"
    about_dir.mkdir(parents=True)
    write_page(
        about_dir / "index.html",
        render_static_page("about", asset_prefix="../", home_href="../", about_href="./"),
    )
    (output_dir / ".nojekyll").write_text("", encoding="utf-8")


def copy_assets(output_dir: Path) -> None:
    assets_dir = output_dir / "assets"
    shutil.copytree(ICONS_DIR, assets_dir / "icons")
    shutil.copytree(MEDIA_LOGOS_DIR, assets_dir / "media-logos")


def render_static_page(page_mode: str, *, asset_prefix: str, home_href: str, about_href: str) -> str:
    html = render_page(page_mode)
    html = html.replace('href="/"', f'href="{home_href}"')
    html = html.replace('href="/about"', f'href="{about_href}"')
    html = html.replace("/assets/", f"{asset_prefix}assets/")
    return html.replace("</body>", STATIC_PREVIEW_SCRIPT + "\n</body>")


def write_page(path: Path, html: str) -> None:
    path.write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
