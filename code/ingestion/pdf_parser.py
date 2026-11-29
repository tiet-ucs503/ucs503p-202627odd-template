"""Text extraction for the file formats accepted by the demo."""
from io import BytesIO
from pathlib import Path
import re


SUPPORTED_SUFFIXES = {".pdf", ".txt", ".md"}


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Unsupported file type {suffix or '(no extension)'}. Use PDF, TXT or Markdown.")
    if not path.is_file():
        raise FileNotFoundError(f"Document not found: {path}")
    if suffix == ".pdf":
        try:
            import pdfplumber
        except ImportError as exc:
            raise RuntimeError("PDF support requires pdfplumber. Install project requirements.") from exc
        pages = []
        with pdfplumber.open(str(path)) as pdf:
            for number, page in enumerate(pdf.pages, 1):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(f"\n[Page {number}]\n{text}")
        content = "\n".join(pages)
    else:
        content = path.read_text(encoding="utf-8-sig", errors="replace")
    content = content.replace("\x00", "")
    content = re.sub(r"[ \t]+", " ", content)
    if not content.strip():
        raise ValueError(f"No extractable text found in {path.name}. Scanned PDFs need OCR before upload.")
    return content.strip()


def extract_uploaded_text(filename: str, content: bytes) -> str:
    """Extract supported uploaded content without writing it to a temporary path."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Unsupported file type {suffix or '(no extension)'}. Use PDF, TXT or Markdown.")
    if not content:
        raise ValueError(f"{Path(filename).name} is empty.")
    if suffix == ".pdf":
        try:
            import pdfplumber
        except ImportError as exc:
            raise RuntimeError("PDF support requires pdfplumber. Install project requirements.") from exc
        pages = []
        try:
            with pdfplumber.open(BytesIO(content)) as pdf:
                for number, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        pages.append(f"\n[Page {number}]\n{page_text}")
        except Exception as exc:
            raise ValueError(f"Unable to read PDF {Path(filename).name}: {exc}") from exc
        extracted = "\n".join(pages)
    else:
        extracted = content.decode("utf-8-sig", errors="replace")
    extracted = extracted.replace("\x00", "")
    extracted = re.sub(r"[ \t]+", " ", extracted)
    if not extracted.strip():
        raise ValueError(f"No extractable text found in {Path(filename).name}. Scanned PDFs need OCR before upload.")
    return extracted.strip()
