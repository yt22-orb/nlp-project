"""Optional OCR support for image-based claims."""

from __future__ import annotations

import base64
import binascii
import tempfile
from pathlib import Path


def extract_text_from_image_data(data_url: str) -> str:
    """Extract text from a browser data URL using optional OCR dependencies."""
    try:
        from PIL import Image, ImageOps
        import pytesseract
    except Exception as exc:
        raise RuntimeError(
            "Image recognition needs OCR dependencies. Install Pillow, pytesseract, "
            "and the tesseract binary, then retry the image upload."
        ) from exc

    if "," not in data_url:
        raise ValueError("Image upload data was invalid.")

    _, encoded = data_url.split(",", 1)
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except binascii.Error as exc:
        raise ValueError("Image upload data could not be decoded.") from exc

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
        temp_file.write(image_bytes)
        temp_path = Path(temp_file.name)

    try:
        image = Image.open(temp_path)
        image = ImageOps.grayscale(image)
        image = ImageOps.autocontrast(image)
        image = image.resize((image.width * 2, image.height * 2))
        text = pytesseract.image_to_string(image)
    finally:
        temp_path.unlink(missing_ok=True)

    return " ".join(text.split())
