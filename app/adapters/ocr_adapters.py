from __future__ import annotations

import io

from PIL import Image

try:
    import pytesseract
except Exception:  # pragma: no cover
    pytesseract = None


class OCRError(Exception):
    pass


class TesseractOCRAdapter:
    def extract_text(self, content: bytes) -> str:
        if pytesseract is None:
            raise OCRError("pytesseract not installed")
        with Image.open(io.BytesIO(content)) as image:
            return pytesseract.image_to_string(image)


class RapidOCRAdapter:
    def __init__(self, cuda_device: str):
        self.cuda_device = cuda_device

    def extract_text(self, content: bytes) -> str:
        # Placeholder for real RapidOCR integration.
        # Keep this adapter isolated so it can be swapped without touching pipelines.
        return ""
