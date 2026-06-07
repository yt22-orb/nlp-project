"""Optional OCR support for image-based claims."""

from __future__ import annotations

import base64
import binascii
import shutil
import tempfile
from pathlib import Path


MAX_IMAGE_BYTES = 8_000_000


def extract_text_from_image_data(data_url: str) -> str:
    """Extract text from a browser data URL using OCR and image cleanup."""
    try:
        from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    except Exception as exc:
        raise RuntimeError(
            "Image recognition needs Pillow. Install project dependencies, then retry the image upload."
        ) from exc

    if "," not in data_url:
        raise ValueError("Image upload data was invalid.")

    header, encoded = data_url.split(",", 1)
    if "image/" not in header:
        raise ValueError("Please upload a PNG, JPG, or WebP image.")

    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except binascii.Error as exc:
        raise ValueError("Image upload data could not be decoded.") from exc
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image upload is too large. Please use an image under 8 MB.")

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
        temp_file.write(image_bytes)
        temp_path = Path(temp_file.name)

    try:
        image = Image.open(temp_path)
        image.load()
        candidates = build_ocr_candidates(image, ImageOps, ImageEnhance, ImageFilter)
        text = best_ocr_text(candidates)
    finally:
        temp_path.unlink(missing_ok=True)

    return " ".join(text.split())


def build_ocr_candidates(image, image_ops, image_enhance, image_filter) -> list[object]:
    image = image.convert("RGB")
    max_side = max(image.width, image.height)
    if max_side < 1800:
        scale = min(3, max(2, 1800 // max(max_side, 1)))
        image = image.resize((image.width * scale, image.height * scale))

    gray = image_ops.grayscale(image)
    gray = image_ops.autocontrast(gray)
    sharp = image_enhance.Sharpness(gray).enhance(1.8)
    contrast = image_enhance.Contrast(sharp).enhance(1.6)
    threshold = contrast.point(lambda pixel: 255 if pixel > 155 else 0)

    return [
        contrast,
        threshold,
        contrast.filter(image_filter.SHARPEN),
    ]


def best_ocr_text(images: list[object]) -> str:
    texts = [text for text in (run_pytesseract(image) for image in images) if text.strip()]
    if not texts and shutil.which("tesseract"):
        texts = [text for text in (run_tesseract_binary(image) for image in images) if text.strip()]
    if not texts:
        raise RuntimeError(
            "No readable text was found in the image. Try a clearer crop with larger, high-contrast text."
        )
    return max(texts, key=lambda value: (len(value.split()), len(value)))


def run_pytesseract(image: object) -> str:
    try:
        import pytesseract

        return pytesseract.image_to_string(image, config="--oem 3 --psm 6")
    except Exception:
        return ""


def run_tesseract_binary(image: object) -> str:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as image_file:
        image_path = Path(image_file.name)
    output_path = image_path.with_suffix("")
    try:
        image.save(image_path)
        import subprocess

        result = subprocess.run(
            ["tesseract", str(image_path), str(output_path), "--oem", "3", "--psm", "6"],
            check=False,
            capture_output=True,
            text=True,
            timeout=12,
        )
        if result.returncode != 0:
            return ""
        text_path = output_path.with_suffix(".txt")
        return text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""
    except Exception:
        return ""
    finally:
        image_path.unlink(missing_ok=True)
        output_path.with_suffix(".txt").unlink(missing_ok=True)
