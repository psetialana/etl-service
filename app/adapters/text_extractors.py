from __future__ import annotations

import csv
import io
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

try:
    from docx import Document as DocxDocument
except Exception:  # pragma: no cover
    DocxDocument = None

try:
    from pptx import Presentation
except Exception:  # pragma: no cover
    Presentation = None


class ExtractionError(Exception):
    pass


class StandardExtractor:
    def extract(self, file_name: str, content: bytes) -> str:
        ext = Path(file_name).suffix.lower()

        if ext == ".txt":
            return content.decode("utf-8", errors="replace")
        if ext == ".csv":
            return self._extract_csv(content)
        if ext in {".xlsx", ".xls"}:
            return self._extract_excel(content)
        if ext == ".docx":
            return self._extract_docx(content)
        if ext == ".pptx":
            return self._extract_pptx(content)
        if ext == ".pdf":
            return self._extract_pdf(content)

        return content.decode("utf-8", errors="replace")

    def _extract_csv(self, content: bytes) -> str:
        text = content.decode("utf-8", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        return "\n".join([" | ".join(row) for row in rows])

    def _extract_excel(self, content: bytes) -> str:
        wb = load_workbook(filename=io.BytesIO(content), data_only=True)
        lines: list[str] = []
        for sheet in wb.worksheets:
            lines.append(f"[Sheet] {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                lines.append(" | ".join(["" if cell is None else str(cell) for cell in row]))
        return "\n".join(lines)

    def _extract_docx(self, content: bytes) -> str:
        if DocxDocument is None:
            raise ExtractionError("python-docx not installed")
        doc = DocxDocument(io.BytesIO(content))
        return "\n".join(paragraph.text for paragraph in doc.paragraphs)

    def _extract_pptx(self, content: bytes) -> str:
        if Presentation is None:
            raise ExtractionError("python-pptx not installed")
        presentation = Presentation(io.BytesIO(content))
        lines: list[str] = []
        for i, slide in enumerate(presentation.slides, start=1):
            lines.append(f"[Slide] {i}")
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    lines.append(shape.text)
        return "\n".join(lines)

    def _extract_pdf(self, content: bytes) -> str:
        reader = PdfReader(io.BytesIO(content))
        lines = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(lines)
