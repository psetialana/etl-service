from pathlib import Path

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
PDF_EXTENSIONS = {".pdf"}
STANDARD_DOC_EXTENSIONS = {".csv", ".txt", ".xlsx", ".xls", ".docx", ".pptx"}


def extension_of(filename: str) -> str:
    return Path(filename).suffix.lower()


def is_image(filename: str) -> bool:
    return extension_of(filename) in IMAGE_EXTENSIONS


def is_pdf(filename: str) -> bool:
    return extension_of(filename) in PDF_EXTENSIONS


def is_pdf_or_image(filename: str) -> bool:
    ext = extension_of(filename)
    return ext in PDF_EXTENSIONS or ext in IMAGE_EXTENSIONS


def is_standard_doc(filename: str) -> bool:
    return extension_of(filename) in STANDARD_DOC_EXTENSIONS
