"""Local web app for validating content against Philippine media coverage."""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from nlp_project.crowdsource import add_crowdsource_submission
from nlp_project.image_ocr import extract_text_from_image_data
from nlp_project.sources import PHILIPPINE_MEDIA_SOURCES
from nlp_project.verifier import validate_content


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MEDIA_LOGOS_DIR = PROJECT_ROOT / "media logos"
ICONS_DIR = PROJECT_ROOT / "icons"

SOURCE_LOGO_FILES = {
    "GMA News": "GMA News.png",
    "ABS-CBN News": "ABS-CBN News.png",
    "ANC": "ANC.png",
    "Philippine Daily Inquirer": "Philippine Daily Inquirer.svg",
    "INQUIRER.net": "INQUIRER.net.svg",
    "Rappler": "Rappler.png",
    "Philippine Center for Investigative Journalism": "Philippine Center for Investigative Journalism.png",
    "VERA Files": "VERA Files.svg",
    "Manila Bulletin": "Manila Bulletin.png",
    "The Philippine Star": "The Philippine Star.svg",
    "Philstar.com": "Philstar.com.svg",
}

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chika Check</title>
  <style>
    :root {
      color-scheme: light;
      --navy: #0b1f3a;
      --sky: #3b82f6;
      --sky-soft: #e8f2ff;
      --off-white: #f8fafc;
      --charcoal: #1f2937;
      --muted: #667085;
      --line: #d9e2ef;
      --panel: #ffffff;
      --true: #16a34a;
      --mostly: #22c55e;
      --misleading: #facc15;
      --false: #dc2626;
      --unverified: #6b7280;
      --shadow: 0 12px 30px rgba(11, 31, 58, .08);
      --shadow-soft: 0 4px 16px rgba(11, 31, 58, .08);
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      font-family: Inter, Poppins, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--off-white);
      color: var(--charcoal);
      line-height: 1.6;
    }

    button, input, textarea { font: inherit; }
    a { color: var(--sky); text-decoration: none; }
    a:hover { text-decoration: underline; }

    :focus-visible {
      outline: 2px solid var(--sky);
      outline-offset: 3px;
    }

    .app-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      min-height: 78px;
      padding: 14px 28px;
      background: var(--navy);
      color: #fff;
      box-shadow: 0 2px 16px rgba(11, 31, 58, .22);
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
    }

    .brand-mark {
      width: 52px;
      height: 52px;
      flex: 0 0 auto;
      border-radius: 12px;
      object-fit: cover;
      object-position: center;
      box-shadow: 0 0 0 2px rgba(255, 255, 255, .22);
    }

    .brand-title {
      margin: 0;
      font-size: 30px;
      line-height: 1.2;
      font-weight: 800;
      letter-spacing: 0;
      color: #fff;
    }

    .brand-tagline {
      margin: 1px 0 0;
      color: rgba(255, 255, 255, .72);
      font-size: 13px;
      font-weight: 500;
    }

    .top-nav {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 14px;
      flex-wrap: wrap;
    }

    .top-link, .language-pill {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      min-height: 42px;
      border: 1px solid transparent;
      border-radius: 8px;
      padding: 9px 13px;
      background: transparent;
      color: #fff;
      font-weight: 700;
      cursor: pointer;
    }

    .top-link:hover, .language-pill:hover {
      background: rgba(255, 255, 255, .1);
      text-decoration: none;
    }

    .top-link.active {
      background: rgba(255, 255, 255, .14);
      border-color: rgba(255, 255, 255, .28);
    }

    .language-pill {
      border-color: rgba(255, 255, 255, .35);
      min-width: 132px;
      justify-content: center;
    }

    .icon {
      width: 22px;
      height: 22px;
      object-fit: contain;
      flex: 0 0 auto;
    }

    .header-icon { filter: brightness(0) invert(1); }

    .layout {
      display: grid;
      grid-template-columns: 260px minmax(0, 1fr) 330px;
      gap: 24px;
      width: min(1500px, calc(100vw - 32px));
      margin: 0 auto;
      padding: 24px 0 32px;
    }

    .sidebar, .right-rail {
      display: grid;
      align-content: start;
      gap: 16px;
    }

    .nav-panel, .mission-card, .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 12px;
      box-shadow: var(--shadow-soft);
    }

    .nav-panel {
      display: grid;
      gap: 4px;
      padding: 14px;
    }

    .side-link {
      display: flex;
      align-items: center;
      gap: 14px;
      width: 100%;
      border: 0;
      border-radius: 8px;
      padding: 13px 14px;
      background: transparent;
      color: var(--charcoal);
      text-align: left;
      font-weight: 650;
      cursor: pointer;
    }

    .side-link.active {
      background: var(--sky-soft);
      color: var(--navy);
    }

    .side-link:hover {
      background: #f1f6ff;
      text-decoration: none;
    }

    .mission-card {
      margin-top: 12px;
      padding: 18px;
    }

    .mission-heading {
      display: flex;
      align-items: center;
      gap: 10px;
      margin: 0 0 8px;
      color: var(--navy);
      font-size: 18px;
      line-height: 1.2;
    }

    .mission-card p {
      margin: 0;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.5;
    }

    .main-content {
      min-width: 0;
      display: grid;
      gap: 18px;
    }

    .about-content { display: none; }

    .about-page .layout {
      grid-template-columns: 260px minmax(0, 1fr);
    }

    .about-page .verify-content,
    .about-page .right-rail {
      display: none;
    }

    .about-page .about-content {
      display: grid;
      align-content: start;
    }

    .about-page .floating-note {
      display: none;
    }

    .about-page-card {
      margin-top: 0;
      min-height: 156px;
      padding: 26px;
    }

    .about-page-card .mission-heading {
      font-size: 24px;
      margin-bottom: 12px;
    }

    .about-page-card p {
      color: var(--navy);
      font-size: 18px;
    }

    .section-label {
      margin: 0 0 10px;
      color: var(--navy);
      font-size: 13px;
      font-weight: 800;
      letter-spacing: .08em;
      text-transform: uppercase;
    }

    .input-shell {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 12px;
      box-shadow: var(--shadow-soft);
      overflow: hidden;
    }

    .tabs {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      border-bottom: 1px solid var(--line);
      background: #fff;
    }

    .tab {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      min-height: 56px;
      border: 0;
      border-right: 1px solid var(--line);
      border-bottom: 3px solid transparent;
      background: #fff;
      color: #667085;
      font-size: 17px;
      font-weight: 750;
      cursor: pointer;
      transition: background .2s ease, color .2s ease, border-color .2s ease;
    }

    .tab:last-child { border-right: 0; }

    .tab.active {
      color: var(--navy);
      border-bottom-color: var(--sky);
      background: #fbfdff;
    }

    .input-body { padding: 16px; }
    .input-wrap { position: relative; }

    textarea, input[type="text"], input[type="file"] {
      width: 100%;
      border: 1px solid #c9d6e8;
      border-radius: 8px;
      background: #fbfdff;
      color: var(--charcoal);
      padding: 14px 16px;
      font-size: 16px;
      resize: vertical;
    }

    textarea {
      min-height: 148px;
      padding-bottom: 48px;
      line-height: 1.55;
    }

    textarea::placeholder, input::placeholder { color: #9aa5b1; }

    input[type="text"] {
      min-height: 54px;
      padding-right: 118px;
    }

    input[type="file"] {
      min-height: 58px;
      background: #fff;
    }

    .char-counter {
      position: absolute;
      right: 14px;
      bottom: 10px;
      padding: 2px 6px;
      color: var(--charcoal);
      background: rgba(251, 253, 255, .88);
      border-radius: 6px;
      font-size: 14px;
      font-weight: 650;
    }

    .input-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      margin-top: 14px;
      flex-wrap: wrap;
    }

    .language-badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-height: 36px;
      padding: 7px 11px;
      border-radius: 8px;
      background: var(--sky-soft);
      color: #1d5fbf;
      font-size: 14px;
      font-weight: 750;
    }

    .primary-button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      min-height: 46px;
      border: 0;
      border-radius: 8px;
      padding: 12px 22px;
      background: var(--navy);
      color: #fff;
      font-weight: 800;
      cursor: pointer;
      box-shadow: 0 8px 18px rgba(11, 31, 58, .22);
      transition: transform .2s ease, box-shadow .2s ease, background .2s ease;
    }

    .primary-button:hover {
      background: #07172d;
      box-shadow: 0 12px 24px rgba(11, 31, 58, .28);
      transform: translateY(-1px);
    }

    .primary-button:disabled {
      opacity: .72;
      cursor: wait;
      transform: none;
    }

    .spinner {
      display: none;
      width: 18px;
      height: 18px;
      border: 2px solid rgba(255, 255, 255, .4);
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin .8s linear infinite;
    }

    .primary-button.loading .spinner { display: block; }
    .hidden { display: none !important; }

    .secondary-button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      min-height: 42px;
      border: 1px solid #bfd4f1;
      border-radius: 8px;
      padding: 10px 14px;
      background: #f7fbff;
      color: var(--navy);
      font-weight: 800;
      cursor: pointer;
    }

    .secondary-button:hover {
      background: var(--sky-soft);
      text-decoration: none;
    }

    .secondary-button:disabled {
      opacity: .68;
      cursor: wait;
    }

    .status-line {
      min-height: 21px;
      color: var(--muted);
      font-size: 14px;
    }

    .error {
      margin-top: 12px;
      color: var(--false);
      font-weight: 750;
    }

    .results-panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 18px;
      box-shadow: var(--shadow-soft);
    }

    .results-heading-row {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }

    .results-heading {
      margin: 0;
      color: var(--navy);
      font-size: 24px;
      line-height: 1.2;
      font-weight: 800;
    }

    .results-count {
      color: var(--charcoal);
      font-size: 15px;
      font-weight: 600;
    }

    .article-list {
      display: grid;
      gap: 12px;
    }

    .article-card {
      display: grid;
      grid-template-columns: 78px minmax(0, 1fr) 96px;
      align-items: center;
      gap: 16px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: #fff;
      box-shadow: 0 2px 10px rgba(11, 31, 58, .05);
      transition: transform .2s ease, border .2s ease, box-shadow .2s ease;
    }

    .article-card:hover {
      transform: translateY(-2px);
      border-color: var(--sky);
      box-shadow: 0 8px 22px rgba(11, 31, 58, .12);
    }

    .source-logo-box {
      width: 58px;
      height: 58px;
      display: grid;
      place-items: center;
      border-radius: 8px;
      background: #fff;
      border: 1px solid #e6edf7;
      box-shadow: 0 2px 8px rgba(11, 31, 58, .08);
      overflow: hidden;
      transition: transform .2s ease;
    }

    .article-card:hover .source-logo-box { transform: scale(1.05); }

    .source-logo {
      width: 48px;
      height: 48px;
      object-fit: contain;
    }

    .source-fallback {
      color: var(--navy);
      font-size: 12px;
      font-weight: 850;
      line-height: 1.1;
      text-align: center;
    }

    .article-title {
      display: inline-block;
      color: var(--navy);
      font-size: 18px;
      line-height: 1.25;
      font-weight: 800;
    }

    .article-snippet {
      margin: 6px 0 0;
      color: var(--charcoal);
      font-size: 15px;
      line-height: 1.45;
    }

    .article-meta {
      margin-top: 6px;
      color: var(--muted);
      font-size: 13px;
    }

    .score-box {
      text-align: right;
      align-self: stretch;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 3px;
    }

    .score-value {
      color: var(--true);
      font-size: 28px;
      line-height: 1;
      font-weight: 900;
    }

    .score-label {
      color: var(--muted);
      font-size: 13px;
      font-weight: 650;
    }

    .read-more {
      color: var(--sky);
      font-size: 14px;
      font-weight: 800;
    }

    .guide {
      margin-top: 18px;
      border-top: 1px solid var(--line);
      padding-top: 16px;
    }

    .guide h3 {
      margin: 0 0 11px;
      color: var(--navy);
      font-size: 18px;
      line-height: 1.2;
      font-weight: 850;
      text-transform: uppercase;
      letter-spacing: .03em;
    }

    .guide-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      align-items: start;
    }

    .guide-image-card {
      display: grid;
      margin: 0;
      border-radius: 10px;
      transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
    }

    .guide-image-card:hover {
      transform: translateY(-2px);
      filter: drop-shadow(0 8px 14px rgba(11, 31, 58, .12));
    }

    .guide-image-card.center-left {
      grid-column: 1 / 2;
      transform: translateX(50%);
    }

    .guide-image-card.center-right {
      grid-column: 2 / 3;
      transform: translateX(50%);
    }

    .guide-image-card.center-left:hover,
    .guide-image-card.center-right:hover {
      transform: translateX(50%) translateY(-2px);
    }

    .guide-image {
      display: block;
      width: 100%;
      height: auto;
      object-fit: contain;
    }

    .skeleton-stack {
      display: grid;
      gap: 12px;
    }

    .skeleton-card {
      display: grid;
      grid-template-columns: 72px minmax(0, 1fr) 92px;
      gap: 16px;
      align-items: center;
      min-height: 92px;
      padding: 14px;
      border-radius: 12px;
      background: #fff;
      box-shadow: var(--shadow-soft);
    }

    .sk {
      position: relative;
      overflow: hidden;
      border-radius: 8px;
      background: #e5e7eb;
    }

    .sk::after {
      content: "";
      position: absolute;
      inset: 0;
      transform: translateX(-100%);
      background: linear-gradient(90deg, transparent, rgba(255, 255, 255, .72), transparent);
      animation: shimmer 1.5s infinite;
    }

    .sk-logo { width: 58px; height: 58px; }
    .sk-title { height: 18px; width: 78%; margin-bottom: 12px; }
    .sk-line { height: 12px; width: 100%; margin-bottom: 8px; }
    .sk-line.short { width: 72%; }
    .sk-score { height: 34px; width: 76px; justify-self: end; }

    .empty-state {
      display: grid;
      justify-items: center;
      text-align: center;
      padding: 26px 10px 10px;
    }

    .empty-art {
      width: min(360px, 72vw);
      height: auto;
      margin-bottom: 10px;
    }

    .empty-state h2 {
      margin: 0;
      color: var(--navy);
      font-size: 36px;
      line-height: 1.15;
      font-weight: 900;
    }

    .empty-state p {
      margin: 10px 0 0;
      color: var(--charcoal);
      font-size: 18px;
      font-weight: 600;
    }

    .suggestions {
      width: min(860px, 100%);
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-top: 22px;
    }

    .suggestion-card {
      display: grid;
      grid-template-columns: 56px minmax(0, 1fr);
      align-items: center;
      gap: 13px;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 15px;
      background: #fff;
      text-align: left;
    }

    .suggestion-icon {
      width: 56px;
      height: 56px;
      display: grid;
      place-items: center;
      border-radius: 50%;
      background: var(--sky-soft);
      color: var(--sky);
    }

    .suggestion-card strong {
      display: block;
      color: var(--navy);
      font-size: 17px;
      line-height: 1.2;
    }

    .suggestion-card span {
      display: block;
      margin-top: 4px;
      color: var(--muted);
      font-size: 14px;
      line-height: 1.35;
    }

    .try-again {
      margin-top: 24px;
      min-width: 260px;
    }

    .panel { padding: 18px; }

    .panel-title {
      display: flex;
      align-items: center;
      gap: 10px;
      margin: 0 0 14px;
      color: var(--navy);
      font-size: 18px;
      line-height: 1.2;
      font-weight: 850;
      text-transform: uppercase;
      letter-spacing: .03em;
    }

    .history-list {
      display: grid;
      gap: 0;
    }

    .history-item {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 36px;
      gap: 10px;
      padding: 11px 0;
      border-bottom: 1px solid var(--line);
    }

    .history-item:last-child { border-bottom: 0; }

    .history-claim {
      color: var(--charcoal);
      font-size: 14px;
      line-height: 1.25;
      font-weight: 750;
    }

    .history-time {
      margin-top: 4px;
      color: var(--muted);
      font-size: 12px;
    }

    .status-dot {
      width: 32px;
      height: 32px;
      object-fit: contain;
      align-self: center;
      justify-self: end;
    }

    .view-history {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      margin-top: 10px;
      color: var(--sky);
      font-weight: 800;
      border: 0;
      background: transparent;
      padding: 0;
      cursor: pointer;
    }

    .credibility-card {
      text-align: center;
      border-color: #bfe4ca;
      background: #f7fff9;
    }

    .credibility-card.neutral {
      border-color: var(--line);
      background: #fff;
    }

    .credibility-icon {
      width: 96px;
      height: 96px;
      object-fit: contain;
      margin: 8px auto 8px;
      display: block;
    }

    .credibility-status {
      margin: 0;
      color: var(--true);
      font-size: 28px;
      line-height: 1.1;
      font-weight: 900;
      text-transform: uppercase;
    }

    .credibility-subtitle {
      margin: 4px 0 10px;
      color: var(--true);
      font-size: 20px;
      line-height: 1.2;
      font-weight: 850;
    }

    .credibility-summary {
      margin: 0;
      color: var(--charcoal);
      font-size: 15px;
      line-height: 1.45;
    }

    .source-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: 9px;
      max-height: 310px;
      overflow: auto;
    }

    .source-list li {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 8px;
      background: #fff;
    }

    .source-list img {
      width: 36px;
      height: 36px;
      object-fit: contain;
      flex: 0 0 auto;
    }

    .source-list strong {
      display: block;
      color: var(--navy);
      font-size: 13px;
      line-height: 1.2;
    }

    .source-list span {
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.2;
    }

    .crowdsource-form {
      display: grid;
      gap: 10px;
    }

    .crowdsource-form input,
    .crowdsource-form textarea {
      width: 100%;
      border: 1px solid #c9d6e8;
      border-radius: 8px;
      background: #fbfdff;
      color: var(--charcoal);
      padding: 10px 12px;
      font-size: 14px;
    }

    .crowdsource-form textarea {
      min-height: 74px;
      resize: vertical;
    }

    .floating-note {
      position: fixed;
      right: 22px;
      bottom: 22px;
      z-index: 20;
      display: grid;
      grid-template-columns: 56px minmax(0, 1fr);
      align-items: center;
      gap: 12px;
      width: min(410px, calc(100vw - 36px));
      border: 1px solid #b7d4ff;
      border-radius: 16px;
      padding: 14px 16px 14px 14px;
      background: rgba(255, 255, 255, .96);
      color: var(--charcoal);
      box-shadow: 0 18px 38px rgba(11, 31, 58, .18), 0 0 0 0 rgba(59, 130, 246, .34);
      animation: noteGlow 2.8s ease-in-out infinite;
      overflow: visible;
    }

    .floating-note::before {
      content: "";
      position: absolute;
      inset: -7px;
      border: 2px solid rgba(59, 130, 246, .42);
      border-radius: 21px;
      opacity: .78;
      animation: notePulse 2.8s ease-in-out infinite;
      pointer-events: none;
    }

    .floating-note::after {
      content: "";
      position: absolute;
      left: 6px;
      top: 50%;
      width: 70px;
      height: 70px;
      border: 2px dashed rgba(11, 31, 58, .36);
      border-radius: 50%;
      transform: translateY(-50%);
      animation: orbitSpin 5s linear infinite;
      pointer-events: none;
    }

    .floating-note-mark {
      position: relative;
      z-index: 1;
      width: 52px;
      height: 52px;
      border-radius: 50%;
      object-fit: cover;
      box-shadow: 0 0 0 4px #fff, 0 7px 18px rgba(59, 130, 246, .24);
    }

    .floating-note strong {
      display: block;
      margin-bottom: 5px;
      color: var(--navy);
      font-size: 15px;
    }

    .floating-note p {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }

    @keyframes shimmer {
      100% { transform: translateX(100%); }
    }

    @keyframes spin {
      to { transform: rotate(360deg); }
    }

    @keyframes noteGlow {
      0%, 100% { box-shadow: 0 18px 38px rgba(11, 31, 58, .18), 0 0 0 0 rgba(59, 130, 246, .26); }
      50% { box-shadow: 0 18px 38px rgba(11, 31, 58, .2), 0 0 0 9px rgba(59, 130, 246, .08); }
    }

    @keyframes notePulse {
      0%, 100% { transform: scale(1); opacity: .64; }
      50% { transform: scale(1.025); opacity: 1; }
    }

    @keyframes orbitSpin {
      to { transform: translateY(-50%) rotate(360deg); }
    }

    @media (max-width: 1199px) {
      .layout { grid-template-columns: 220px minmax(0, 1fr); }
      .about-page .layout { grid-template-columns: 220px minmax(0, 1fr); }
      .right-rail {
        grid-column: 1 / -1;
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .guide-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }

    @media (max-width: 820px) {
      .app-header {
        align-items: flex-start;
        flex-direction: column;
      }
      .top-nav {
        width: 100%;
        justify-content: flex-start;
      }
      .layout {
        grid-template-columns: 1fr;
        gap: 12px;
      }
      .about-page .layout { grid-template-columns: 1fr; }
      .nav-panel { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .right-rail { grid-template-columns: 1fr; }
      .article-card { grid-template-columns: 66px minmax(0, 1fr); }
      .score-box {
        grid-column: 2;
        flex-direction: row;
        align-items: center;
        justify-content: space-between;
        text-align: left;
      }
      .guide-grid, .suggestions { grid-template-columns: 1fr; }
      .guide-image-card.center-left,
      .guide-image-card.center-right {
        grid-column: auto;
        transform: none;
      }

      .guide-image-card.center-left:hover,
      .guide-image-card.center-right:hover {
        transform: translateY(-2px);
      }
    }

    @media (max-width: 560px) {
      .app-header { padding: 14px 18px; }
      .brand-title { font-size: 24px; }
      .layout {
        width: min(100% - 20px, 1500px);
        padding-top: 14px;
        gap: 10px;
      }
      .top-link, .language-pill {
        padding: 8px 10px;
        font-size: 14px;
      }
      .tabs { grid-template-columns: 1fr; }
      .tab {
        border-right: 0;
        border-bottom: 1px solid var(--line);
      }
      .tab.active { border-bottom: 3px solid var(--sky); }
      .primary-button { width: 100%; }
      .nav-panel { grid-template-columns: 1fr; }
      .empty-state h2 { font-size: 30px; }
      .floating-note {
        right: 10px;
        bottom: 10px;
        grid-template-columns: 48px minmax(0, 1fr);
        width: calc(100vw - 20px);
      }
      .floating-note-mark {
        width: 46px;
        height: 46px;
      }
      .floating-note::after {
        left: 4px;
        width: 62px;
        height: 62px;
      }
    }
  </style>
</head>
<body class="__PAGE_CLASS__">
  <header class="app-header">
    <div class="brand" aria-label="Chika Check">
      <img class="brand-mark" src="__BRAND_LOGO__" alt="Chika Check logo">
      <div>
        <h1 class="brand-title">Chika Check</h1>
        <p class="brand-tagline">Verify. Inform. Trust.</p>
      </div>
    </div>
    <nav class="top-nav" aria-label="Primary navigation">
      <a class="top-link __VERIFY_ACTIVE__" href="/"><img class="icon header-icon" src="__ICON_SEARCH__" alt=""> Verify</a>
      <a class="top-link __ABOUT_ACTIVE__" href="/about"><img class="icon header-icon" src="__ICON_CHECK_NAVY__" alt=""> About Us</a>
    </nav>
  </header>

  <main class="layout">
    <aside class="sidebar" aria-label="Chika Check navigation">
      <nav class="nav-panel">
        <a class="side-link __VERIFY_ACTIVE__" href="/"><img class="icon" src="__ICON_SEARCH__" alt=""> Verify</a>
        <a class="side-link __ABOUT_ACTIVE__" href="/about"><img class="icon" src="__ICON_CHECK_NAVY__" alt=""> About Us</a>
      </nav>
    </aside>

    <section class="main-content verify-content" id="verify" aria-label="Verification workspace">
      <section aria-labelledby="input-title">
        <h2 class="section-label" id="input-title">Input Section</h2>
        <div class="input-shell">
          <div class="tabs" role="tablist" aria-label="Input type">
            <button class="tab active" id="textTab" type="button" role="tab" aria-selected="true" aria-controls="textPanel">
              <img class="icon" src="__ICON_DOCUMENT__" alt=""> Caption
            </button>
          </div>
          <div class="input-body">
            <div class="input-wrap" id="textPanel" role="tabpanel" aria-labelledby="textTab">
              <textarea id="textInput" placeholder="Paste a Facebook or social media caption here..." aria-label="Social media caption"></textarea>
              <span class="char-counter" id="charCounter">0 / No limit</span>
            </div>
            <div class="input-footer">
              <span class="language-badge" id="languageBadge">
                <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
                  <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/>
                  <path d="M3 12h18M12 3c2.4 2.7 3.6 5.7 3.6 9s-1.2 6.3-3.6 9M12 3c-2.4 2.7-3.6 5.7-3.6 9s1.2 6.3 3.6 9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                </svg>
                <span id="languageLabel">Language auto-detect ready</span>
              </span>
              <button class="primary-button" id="verifyBtn" type="button">
                <span class="spinner" aria-hidden="true"></span>
                <img class="icon header-icon" src="__ICON_SEARCH__" alt="">
                <span id="verifyText">Verify Claim</span>
              </button>
            </div>
            <div class="status-line" id="status" role="status" aria-live="polite"></div>
            <div class="error" id="error" role="alert"></div>
          </div>
        </div>
      </section>

      <section class="results-panel" id="resultsPanel" aria-labelledby="results-title">
        <div class="results-heading-row">
          <div>
            <h2 class="section-label">Results Section</h2>
            <h3 class="results-heading" id="results-title">Ready to verify</h3>
          </div>
          <span class="results-count" id="resultsCount">Paste a caption to begin.</span>
        </div>
        <div id="report">
          <div class="empty-state">
            <svg class="empty-art" viewBox="0 0 420 260" role="img" aria-label="Search illustration">
              <defs><linearGradient id="lensGradient" x1="0" x2="1"><stop offset="0" stop-color="#b9dcff"/><stop offset="1" stop-color="#3b82f6"/></linearGradient></defs>
              <ellipse cx="210" cy="224" rx="130" ry="14" fill="#d7e9ff"/>
              <path d="M89 182c5-40 29-73 66-87 25-63 111-67 144-12 43 3 75 39 75 83 0 9-1 17-4 25H86c0-3 1-6 3-9Z" fill="#e8f2ff"/>
              <circle cx="220" cy="102" r="72" fill="#f8fbff" stroke="url(#lensGradient)" stroke-width="18"/>
              <path d="m274 157 58 58" stroke="#3b82f6" stroke-width="26" stroke-linecap="round"/>
              <text x="220" y="133" text-anchor="middle" font-family="Arial, sans-serif" font-size="94" font-weight="700" fill="#3b82f6">?</text>
              <path d="M66 142h26M79 129v26M338 66h26M351 53v26" stroke="#9fcbff" stroke-width="6" stroke-linecap="round"/>
            </svg>
            <h2>Start with a claim</h2>
            <p>Chika Check will compare it with trusted Philippine media coverage.</p>
          </div>
        </div>
        <div class="guide" id="how-it-works">
          <h3>Credibility Guide</h3>
          <div class="guide-grid">
            <figure class="guide-image-card">
              <img class="guide-image" src="__GUIDE_IMAGE_TRUE__" alt="True - verified by multiple sources">
            </figure>
            <figure class="guide-image-card">
              <img class="guide-image" src="__GUIDE_IMAGE_MOSTLY__" alt="Mostly true - supported by credible sources">
            </figure>
            <figure class="guide-image-card">
              <img class="guide-image" src="__GUIDE_IMAGE_MISLEADING__" alt="Misleading - partially false or out of context">
            </figure>
            <figure class="guide-image-card center-left">
              <img class="guide-image" src="__GUIDE_IMAGE_FALSE__" alt="False - contradicts trusted sources">
            </figure>
            <figure class="guide-image-card center-right">
              <img class="guide-image" src="__GUIDE_IMAGE_UNVERIFIED__" alt="Unverified - insufficient data">
            </figure>
          </div>
        </div>
      </section>
    </section>

    <section class="main-content about-content" id="about-us" aria-label="About Chika Check">
      <section class="mission-card about-page-card" aria-labelledby="about-page-title">
        <h2 class="mission-heading" id="about-page-title"><img class="icon" src="__ICON_CHECK_NAVY__" alt=""> About Us</h2>
        <p>CS33S1 NLP Project:&gt;</p>
      </section>
    </section>

    <aside class="right-rail" aria-label="Verification support panels">
      <section class="panel">
        <h2 class="panel-title"><img class="icon" src="__ICON_HISTORY__" alt=""> Search History</h2>
        <div class="history-list" id="historyList"></div>
        <button class="view-history" id="viewHistoryBtn" type="button">View all history &gt;</button>
      </section>

      <section class="panel credibility-card neutral" id="credibilityCard">
        <h2 class="panel-title">Credibility Result</h2>
        <img class="credibility-icon" id="credibilityIcon" src="__ICON_STATUS_UNVERIFIED__" alt="">
        <p class="credibility-status" id="credibilityStatus">Awaiting Claim</p>
        <p class="credibility-subtitle" id="credibilitySubtitle">No analysis yet</p>
        <p class="credibility-summary" id="credibilitySummary">Submit a social media caption to compare it with trusted Philippine media sources.</p>
      </section>

      <section class="panel">
        <h2 class="panel-title">Trusted Sources</h2>
        <ul class="source-list">__SOURCES__</ul>
      </section>

      <section class="panel">
        <h2 class="panel-title">Crowdsource Recent Lead</h2>
        <div class="crowdsource-form">
          <input id="leadUrl" type="url" placeholder="Paste a recent trusted article link" aria-label="Recent article link">
          <textarea id="leadNote" placeholder="Short note or caption to connect it with future checks" aria-label="Crowdsource note"></textarea>
          <button class="secondary-button" id="leadSubmit" type="button">Submit Lead</button>
          <p class="status-line" id="leadStatus" role="status" aria-live="polite"></p>
        </div>
      </section>
    </aside>
  </main>

  <aside class="floating-note" aria-label="Project notice">
    <img class="floating-note-mark" src="__BRAND_LOGO__" alt="">
    <span>
      <strong>Caption checker reminder</strong>
      <p>Use Chika Check for Facebook or social captions, but do not rely on it fully yet. Data is limited, so treat it as an early warning and double-check trusted sources before sharing.</p>
    </span>
  </aside>

  <script>
    const sourceLogos = __SOURCE_LOGOS__;
    const icons = __ICONS__;
    const textTab = document.getElementById('textTab');
    const textPanel = document.getElementById('textPanel');
    const textInput = document.getElementById('textInput');
    const charCounter = document.getElementById('charCounter');
    const languageLabel = document.getElementById('languageLabel');
    const verifyBtn = document.getElementById('verifyBtn');
    const verifyText = document.getElementById('verifyText');
    const statusEl = document.getElementById('status');
    const errorEl = document.getElementById('error');
    const reportEl = document.getElementById('report');
    const resultsTitle = document.getElementById('results-title');
    const resultsCount = document.getElementById('resultsCount');
    const historyList = document.getElementById('historyList');
    const credibilityCard = document.getElementById('credibilityCard');
    const credibilityIcon = document.getElementById('credibilityIcon');
    const credibilityStatus = document.getElementById('credibilityStatus');
    const credibilitySubtitle = document.getElementById('credibilitySubtitle');
    const credibilitySummary = document.getElementById('credibilitySummary');
    const viewHistoryBtn = document.getElementById('viewHistoryBtn');
    const leadUrl = document.getElementById('leadUrl');
    const leadNote = document.getElementById('leadNote');
    const leadSubmit = document.getElementById('leadSubmit');
    const leadStatus = document.getElementById('leadStatus');
    let mode = 'text';
    let lastHistoryExpanded = false;

    const filipinoTerms = new Set(['ako', 'ang', 'ano', 'at', 'ayon', 'ba', 'dahil', 'din', 'dito', 'hindi', 'ka', 'kailangan', 'kung', 'lang', 'may', 'mga', 'mo', 'na', 'ng', 'nito', 'pa', 'para', 'po', 'rin', 'sa', 'si', 'sila', 'tayo', 'wala']);

    function setMode() {
      mode = 'text';
      textTab.classList.add('active');
      textTab.setAttribute('aria-selected', 'true');
      textPanel.classList.remove('hidden');
      updateLanguageBadge();
      updateCounter();
    }

    function activeContent() {
      return textInput.value;
    }

    function updateCounter() {
      const count = textInput.value.length;
      charCounter.textContent = `${count} / No limit`;
      charCounter.classList.remove('hidden');
    }

    function detectLanguage(text) {
      const words = text.toLowerCase().match(/[a-zñ]+/g) || [];
      if (!words.length) return { mode: 'multilingual', label: 'Language auto-detect ready' };
      const filipinoHits = words.filter((word) => filipinoTerms.has(word)).length;
      const filipinoRatio = filipinoHits / Math.max(words.length, 1);
      if (filipinoHits >= 3 || filipinoRatio > 0.12 || /\\b(?:hindi|kailangan|pilipinas|pangulong|gobyerno)\\b/i.test(text)) {
        return { mode: 'filipino', label: 'Filipino detected' };
      }
      return { mode: 'english', label: 'English detected' };
    }

    function updateLanguageBadge() {
      languageLabel.textContent = detectLanguage(activeContent()).label;
    }

    function setLoading(isLoading) {
      verifyBtn.disabled = isLoading;
      verifyBtn.classList.toggle('loading', isLoading);
      verifyText.textContent = isLoading ? 'Verifying...' : 'Verify Claim';
    }

    function setLeadLoading(isLoading) {
      leadSubmit.disabled = isLoading;
      leadSubmit.textContent = isLoading ? 'Submitting...' : 'Submit Lead';
    }

    function renderSkeleton() {
      resultsTitle.textContent = 'Checking trusted sources';
      resultsCount.textContent = 'Scraping Philippine media coverage...';
      reportEl.innerHTML = `
        <div class="skeleton-stack" aria-label="Loading results">
          ${Array.from({ length: 3 }).map(() => `
            <div class="skeleton-card">
              <div class="sk sk-logo"></div>
              <div><div class="sk sk-title"></div><div class="sk sk-line"></div><div class="sk sk-line short"></div></div>
              <div class="sk sk-score"></div>
            </div>
          `).join('')}
        </div>`;
    }

    async function verifyClaim() {
      errorEl.textContent = '';
      statusEl.textContent = '';
      renderSkeleton();
      setLoading(true);
      const language = detectLanguage(activeContent());
      const payload = {
        content: textInput.value,
        inputMode: 'text',
        languageMode: language.mode
      };
      try {
        const response = await fetch('/api/verify', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Verification failed.');
        renderReport(data);
        addHistory(data, payload.content);
        renderHistory();
        statusEl.textContent = 'Report ready';
      } catch (error) {
        resultsTitle.textContent = 'Unable to verify';
        resultsCount.textContent = 'Please adjust the input and try again.';
        renderNoResults();
        errorEl.textContent = error.message;
        updateCredibility(null);
        statusEl.textContent = '';
      } finally {
        setLoading(false);
      }
    }

    async function submitLead() {
      leadStatus.textContent = '';
      const payload = {
        url: leadUrl.value,
        note: leadNote.value,
        caption: textInput.value
      };
      setLeadLoading(true);
      try {
        const response = await fetch('/api/crowdsource', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Could not save the lead.');
        leadUrl.value = '';
        leadNote.value = '';
        leadStatus.textContent = 'Recent lead saved for future checks.';
      } catch (error) {
        leadStatus.textContent = error.message;
      } finally {
        setLeadLoading(false);
      }
    }

    function renderReport(data) {
      updateCredibility(data);
      if (!data.matches || data.matches.length === 0) {
        resultsTitle.textContent = 'No results found';
        resultsCount.textContent = 'No matching articles found.';
        renderNoResults();
        return;
      }
      resultsTitle.textContent = 'Top Matching Articles';
      resultsCount.textContent = `${data.matches.length} matches found`;
      reportEl.innerHTML = `<div class="article-list">${data.matches.slice(0, 8).map(renderArticleCard).join('')}</div>`;
    }

    function renderArticleCard(match) {
      const percent = Math.round(match.similarity * 100);
      const weightedPercent = Math.round(Number(match.weighted_score || match.similarity || 0) * 100);
      const logoUrl = sourceLogos[match.source];
      const logo = logoUrl
        ? `<img class="source-logo" src="${escapeHtml(logoUrl)}" alt="${escapeHtml(match.source)} logo" onerror="this.replaceWith(sourceFallback('${escapeAttr(match.source)}'))">`
        : `<span class="source-fallback">${escapeHtml(initials(match.source))}</span>`;
      const snippet = match.snippet || 'Related coverage found from this trusted media source.';
      const published = formatPublishedTime(match);
      return `
        <article class="article-card">
          <div class="source-logo-box">${logo}</div>
          <div>
            <a class="article-title" href="${escapeHtml(match.url)}" target="_blank" rel="noreferrer">${escapeHtml(match.title)}</a>
            <p class="article-snippet">${escapeHtml(snippet)}</p>
            <div class="article-meta">${escapeHtml(match.source)} &middot; ${escapeHtml(published)}</div>
          </div>
          <div class="score-box">
            <div><div class="score-value">${weightedPercent}%</div><div class="score-label">Evidence</div><div class="score-label">${percent}% match</div></div>
            <a class="read-more" href="${escapeHtml(match.source_search_url || match.url)}" target="_blank" rel="noreferrer">Read more &gt;</a>
          </div>
        </article>`;
    }

    function formatPublishedTime(match) {
      if (typeof match.age_hours === 'number') {
        if (match.age_hours < 1) return 'published under 1 hour ago';
        if (match.age_hours < 24) return `published ${Math.round(match.age_hours)} hours ago`;
        return `published ${Math.round(match.age_hours / 24)} days ago`;
      }
      return match.published || 'date unavailable';
    }

    function sourceFallback(source) {
      const span = document.createElement('span');
      span.className = 'source-fallback';
      span.textContent = initials(source);
      return span;
    }

    function renderNoResults() {
      reportEl.innerHTML = `
        <div class="empty-state">
          <svg class="empty-art" viewBox="0 0 420 260" role="img" aria-label="No results illustration">
            <defs><linearGradient id="noResultsLens" x1="0" x2="1"><stop offset="0" stop-color="#b9dcff"/><stop offset="1" stop-color="#3b82f6"/></linearGradient></defs>
            <ellipse cx="210" cy="224" rx="130" ry="14" fill="#d7e9ff"/>
            <path d="M89 182c5-40 29-73 66-87 25-63 111-67 144-12 43 3 75 39 75 83 0 9-1 17-4 25H86c0-3 1-6 3-9Z" fill="#e8f2ff"/>
            <circle cx="220" cy="102" r="72" fill="#f8fbff" stroke="url(#noResultsLens)" stroke-width="18"/>
            <path d="m274 157 58 58" stroke="#3b82f6" stroke-width="26" stroke-linecap="round"/>
            <text x="220" y="133" text-anchor="middle" font-family="Arial, sans-serif" font-size="94" font-weight="700" fill="#3b82f6">?</text>
            <path d="M66 142h26M79 129v26M338 66h26M351 53v26" stroke="#9fcbff" stroke-width="6" stroke-linecap="round"/>
          </svg>
          <h2>No results found</h2>
          <p>We couldn't find matching articles for your claim.</p>
          <div class="suggestions">
            ${suggestion('edit', 'Try a different claim', 'Adjust your keywords or provide more details.')}
            ${suggestion('wifi', 'Check your internet connection', "Make sure you're online and try again.")}
            ${suggestion('refresh', 'Rephrase your search', 'Try using different words or phrasing.')}
          </div>
          <button class="primary-button try-again" type="button" onclick="focusInput()">Try Again</button>
        </div>`;
    }

    function suggestion(kind, title, text) {
      const paths = {
        edit: '<path d="M7 17.5V21h3.5L20.7 10.8l-3.5-3.5L7 17.5Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="m15.8 8.7 3.5 3.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
        wifi: '<path d="M4 9.5c4.8-4 11.2-4 16 0M7 13c3-2.3 7-2.3 10 0M10 16.5c1.2-.8 2.8-.8 4 0" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="20" r="1.5" fill="currentColor"/>',
        refresh: '<path d="M20 7v5h-5M4 17v-5h5M18.2 12a6.2 6.2 0 0 0-10.7-4.2L4 11.3M5.8 12a6.2 6.2 0 0 0 10.7 4.2L20 12.7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
      };
      return `<div class="suggestion-card"><span class="suggestion-icon"><svg width="32" height="32" viewBox="0 0 24 24" aria-hidden="true">${paths[kind]}</svg></span><span><strong>${escapeHtml(title)}</strong><span>${escapeHtml(text)}</span></span></div>`;
    }

    function updateCredibility(data) {
      const state = data ? credibilityForReport(data) : {
        key: 'unverified',
        label: 'Awaiting Claim',
        subtitle: 'No analysis yet',
        summary: 'Submit a social media caption to compare it with trusted Philippine media sources.',
        icon: icons.unverified,
        color: '#6b7280',
        neutral: true
      };
      credibilityCard.classList.toggle('neutral', Boolean(state.neutral));
      credibilityIcon.src = state.icon;
      credibilityStatus.textContent = state.label;
      credibilitySubtitle.textContent = state.subtitle;
      credibilitySummary.textContent = state.summary;
      credibilityStatus.style.color = state.color;
      credibilitySubtitle.style.color = state.color;
    }

    function credibilityForReport(data) {
      const sourceCount = new Set((data.matches || []).filter((match) => match.similarity >= 0.18).map((match) => match.source)).size;
      const confidence = Number(data.confidence || 0);
      if (sourceCount >= 2 || confidence >= 0.8) {
        return { key: 'true', label: 'Verified', subtitle: `Matches ${Math.max(sourceCount, 2)}+ sources`, summary: data.summary, icon: icons.true, color: '#16a34a' };
      }
      if ((data.matches || []).length > 0 || confidence >= 0.55) {
        return { key: 'mostly', label: 'Mostly True', subtitle: 'Supported by limited coverage', summary: data.summary, icon: icons.mostly, color: '#22c55e' };
      }
      return { key: 'unverified', label: 'Unverified', subtitle: 'Limited coverage', summary: data.summary || 'There is not enough reliable information available to verify this claim.', icon: icons.unverified, color: '#6b7280' };
    }

    function addHistory(data, fallbackClaim) {
      const state = credibilityForReport(data);
      const claim = (data.claims && data.claims[0]) || fallbackClaim || 'Submitted claim';
      const history = getHistory();
      history.unshift({ claim: claim.slice(0, 120), time: new Date().toISOString(), status: state.key });
      localStorage.setItem('chikaCheckHistory', JSON.stringify(history.slice(0, 20)));
    }

    function getHistory() {
      try { return JSON.parse(localStorage.getItem('chikaCheckHistory') || '[]'); }
      catch { return []; }
    }

    function renderHistory() {
      const history = getHistory();
      if (!history.length) {
        historyList.innerHTML = '<p class="status-line">No searches yet. Verified claims will appear here.</p>';
        return;
      }
      const visible = lastHistoryExpanded ? history : history.slice(0, 6);
      historyList.innerHTML = visible.map((item) => `
        <div class="history-item">
          <div><div class="history-claim">${escapeHtml(item.claim)}</div><div class="history-time">${relativeTime(item.time)}</div></div>
          <img class="status-dot" src="${escapeHtml(historyIcon(item.status))}" alt="${escapeHtml(item.status)} status">
        </div>
      `).join('');
      viewHistoryBtn.textContent = lastHistoryExpanded ? 'Show recent history' : 'View all history >';
    }

    function historyIcon(status) {
      if (status === 'true') return icons.true;
      if (status === 'mostly') return icons.mostly;
      if (status === 'false') return icons.false;
      if (status === 'misleading') return icons.misleading;
      return icons.unverified;
    }

    function relativeTime(iso) {
      const diff = Date.now() - new Date(iso).getTime();
      const minutes = Math.max(1, Math.round(diff / 60000));
      if (minutes < 60) return `${minutes} min ago`;
      const hours = Math.round(minutes / 60);
      if (hours < 24) return `${hours} hours ago`;
      const days = Math.round(hours / 24);
      return `${days} days ago`;
    }

    function focusInput() {
      textInput.focus();
    }

    function initials(value) {
      return String(value || '').split(/\\s+/).filter(Boolean).slice(0, 3).map((part) => part[0].toUpperCase()).join('');
    }

    function escapeAttr(value) {
      return String(value).replaceAll('\\\\', '\\\\\\\\').replaceAll("'", "\\\\'");
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#039;');
    }

    textTab.addEventListener('click', setMode);
    textInput.addEventListener('input', () => { updateCounter(); updateLanguageBadge(); });
    verifyBtn.addEventListener('click', verifyClaim);
    viewHistoryBtn.addEventListener('click', () => { lastHistoryExpanded = !lastHistoryExpanded; renderHistory(); });
    leadSubmit.addEventListener('click', submitLead);

    updateCounter();
    updateLanguageBadge();
    renderHistory();
  </script>
</body>
</html>"""


class VerifyHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        request_path = urlparse(self.path).path
        if request_path in {"/", "/index.html"}:
            self.respond_html(render_page("verify"))
            return
        if request_path in {"/about", "/about/"}:
            self.respond_html(render_page("about"))
            return
        if request_path.startswith("/assets/media-logos/"):
            self.respond_asset(MEDIA_LOGOS_DIR, request_path.removeprefix("/assets/media-logos/"))
            return
        if request_path.startswith("/assets/icons/"):
            self.respond_asset(ICONS_DIR, request_path.removeprefix("/assets/icons/"))
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        request_path = urlparse(self.path).path
        if request_path == "/api/crowdsource":
            self.handle_crowdsource_post()
            return
        if request_path != "/api/verify":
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

    def handle_crowdsource_post(self) -> None:
        try:
            size = int(self.headers.get("content-length", "0"))
            if size > 100_000:
                self.respond_json({"error": "Submission is too large."}, status=HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                return
            payload = json.loads(self.rfile.read(size) or b"{}")
            item = add_crowdsource_submission(
                url=str(payload.get("url", "")),
                caption=str(payload.get("caption", "")),
                note=str(payload.get("note", "")),
            )
            self.respond_json({"ok": True, "submission": item})
        except Exception as exc:
            self.respond_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

    def respond_asset(self, root: Path, raw_relative_path: str) -> None:
        try:
            relative_path = Path(unquote(raw_relative_path))
            asset_path = (root / relative_path).resolve()
            root_path = root.resolve()
            if root_path not in asset_path.parents and asset_path != root_path:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            if not asset_path.is_file():
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            content_type = mimetypes.guess_type(asset_path.name)[0] or "application/octet-stream"
            body = asset_path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            self.send_error(HTTPStatus.NOT_FOUND)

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


def render_page(page_mode: str = "verify") -> str:
    page_mode = "about" if page_mode == "about" else "verify"
    source_logos = {
        source: asset_url("media-logos", filename)
        for source, filename in SOURCE_LOGO_FILES.items()
        if (MEDIA_LOGOS_DIR / filename).is_file()
    }
    icons = {
        "search": asset_url("icons", "transparent/search-navy.png"),
        "info": asset_url("icons", "transparent/info-circle-navy.png"),
        "history": asset_url("icons", "transparent/history-navy.png"),
        "document": asset_url("icons", "transparent/document-navy.png"),
        "link": asset_url("icons", "transparent/link-navy.png"),
        "image": asset_url("icons", "transparent/image-navy.png"),
        "settings": asset_url("icons", "transparent/settings-navy.png"),
        "checkNavy": asset_url("icons", "transparent/check-circle-navy.png"),
        "true": asset_url("icons", "transparent/check-circle-green.png"),
        "mostly": asset_url("icons", "transparent/check-circle-light-green.png"),
        "misleading": asset_url("icons", "transparent/warning-yellow.png"),
        "false": asset_url("icons", "transparent/x-circle-red.png"),
        "unverified": asset_url("icons", "transparent/question-circle-gray.png"),
    }
    guide_images = {
        "true": asset_url(
            "icons",
            "credibility guide images/transparent/true-verified-by-multiple-sources.png",
        ),
        "mostly": asset_url(
            "icons",
            "credibility guide images/transparent/mostly-true-supported-by-credible-sources.png",
        ),
        "misleading": asset_url(
            "icons",
            "credibility guide images/transparent/misleading-partially-false-or-out-of-context.png",
        ),
        "false": asset_url(
            "icons",
            "credibility guide images/transparent/false-contradicts-trusted-sources.png",
        ),
        "unverified": asset_url(
            "icons",
            "credibility guide images/transparent/unverified-insufficient-data.png",
        ),
    }
    sources_html = "".join(
        render_source_item(source.name, source.domain, source_logos.get(source.name, ""))
        for source in PHILIPPINE_MEDIA_SOURCES
    )
    replacements = {
        "__PAGE_CLASS__": f"{page_mode}-page",
        "__VERIFY_ACTIVE__": "active" if page_mode == "verify" else "",
        "__ABOUT_ACTIVE__": "active" if page_mode == "about" else "",
        "__SOURCES__": sources_html,
        "__SOURCE_LOGOS__": json.dumps(source_logos),
        "__ICONS__": json.dumps(icons),
        "__BRAND_LOGO__": asset_url("icons", "brand/chika_check_logo_2.png"),
        "__ICON_SEARCH__": icons["search"],
        "__ICON_INFO__": icons["info"],
        "__ICON_HISTORY__": icons["history"],
        "__ICON_DOCUMENT__": icons["document"],
        "__ICON_LINK__": icons["link"],
        "__ICON_IMAGE__": icons["image"],
        "__ICON_CHECK_NAVY__": icons["checkNavy"],
        "__ICON_STATUS_TRUE__": icons["true"],
        "__ICON_STATUS_MOSTLY__": icons["mostly"],
        "__ICON_STATUS_MISLEADING__": icons["misleading"],
        "__ICON_STATUS_FALSE__": icons["false"],
        "__ICON_STATUS_UNVERIFIED__": icons["unverified"],
        "__GUIDE_IMAGE_TRUE__": guide_images["true"],
        "__GUIDE_IMAGE_MOSTLY__": guide_images["mostly"],
        "__GUIDE_IMAGE_MISLEADING__": guide_images["misleading"],
        "__GUIDE_IMAGE_FALSE__": guide_images["false"],
        "__GUIDE_IMAGE_UNVERIFIED__": guide_images["unverified"],
    }
    page = PAGE
    for placeholder, value in replacements.items():
        page = page.replace(placeholder, value)
    return page


def render_source_item(name: str, domain: str, logo_url: str) -> str:
    logo = (
        f'<img src="{logo_url}" alt="{html_escape(name)} logo">'
        if logo_url
        else f'<span class="source-fallback">{html_escape(initials(name))}</span>'
    )
    return (
        f"<li>{logo}<span><strong>{html_escape(name)}</strong>"
        f"<span>{html_escape(domain)}</span></span></li>"
    )


def asset_url(kind: str, relative_path: str) -> str:
    root = MEDIA_LOGOS_DIR if kind == "media-logos" else ICONS_DIR
    asset_path = root / relative_path
    version = f"?v={int(asset_path.stat().st_mtime)}" if asset_path.is_file() else ""
    return f"/assets/{kind}/" + quote(relative_path.replace("\\", "/"), safe="/") + version


def initials(value: str) -> str:
    return "".join(part[:1].upper() for part in value.split()[:3])


def html_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#039;")
    )


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), VerifyHandler)
    print(f"Chika Check running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
