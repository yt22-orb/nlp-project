"""Command-line interface for the NLP project."""

from __future__ import annotations

import argparse
import json

from nlp_project.pipeline import train_demo_pipeline
from nlp_project.text_processing import preprocess
from nlp_project.verifier import validate_content
from nlp_project.web_app import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run NLP project utilities.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    tokens_parser = subparsers.add_parser("tokens", help="Preprocess text into tokens.")
    tokens_parser.add_argument("text", help="Text to tokenize.")
    tokens_parser.add_argument(
        "--keep-stopwords",
        action="store_true",
        help="Keep common stopwords in the output.",
    )

    demo_parser = subparsers.add_parser("demo", help="Run the demo sentiment model.")
    demo_parser.add_argument("text", help="Text to classify.")

    verify_parser = subparsers.add_parser(
        "verify",
        help="Validate a link or text against Philippine media coverage.",
    )
    verify_parser.add_argument("content", help="URL or text to validate.")

    serve_parser = subparsers.add_parser("serve", help="Start the local web app.")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host to bind.")
    serve_parser.add_argument("--port", default=8000, type=int, help="Port to bind.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "tokens":
        tokens = preprocess(args.text, keep_stopwords=args.keep_stopwords)
        print("\n".join(tokens))
        return 0

    if args.command == "demo":
        pipeline = train_demo_pipeline()
        label, scores = pipeline.predict(args.text)
        print(f"label={label}")
        for score_label in sorted(scores):
            print(f"{score_label}_log_score={scores[score_label]:.4f}")
        return 0

    if args.command == "verify":
        report = validate_content(args.content)
        print(json.dumps(report.to_dict(), indent=2))
        return 0

    if args.command == "serve":
        run(host=args.host, port=args.port)
        return 0

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
