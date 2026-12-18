from dataclasses import dataclass
from pathlib import Path
import fitz  # PyMuPDF

from app.services.llm_provider import LLMProvider


DIGITAL_TEXT_THRESHOLD_CHARS = 100


@dataclass
class ExtractedPageData:
    page_number: int
    extraction_method: str  # "pymupdf" | "gemini_vision"
    raw_text: str
    ocr_confidence: float


async def extract_document_pages(
    file_path: Path,
    mime_type: str,
    llm_provider: LLMProvider,
) -> list[ExtractedPageData]:
    """
    Extract text page-by-page from a PDF (PyMuPDF first, Gemini Vision fallback for scanned pages)
    or from a single uploaded textbook photo.
    """
    if mime_type.startswith("image/"):
        image_bytes = file_path.read_bytes()
        text = await llm_provider.extract_text_from_image(image_bytes, mime_type)
        return [
            ExtractedPageData(
                page_number=1,
                extraction_method="gemini_vision",
                raw_text=text,
                ocr_confidence=0.9 if len(text) >= 50 else 0.35,
            )
        ]

    pages: list[ExtractedPageData] = []
    doc = fitz.open(str(file_path))
    try:
        for idx, page in enumerate(doc):
            page_num = idx + 1
            text = (page.get_text("text") or "").strip()
            if len(text) >= DIGITAL_TEXT_THRESHOLD_CHARS:
                pages.append(
                    ExtractedPageData(
                        page_number=page_num,
                        extraction_method="pymupdf",
                        raw_text=text,
                        ocr_confidence=1.0,
                    )
                )
            else:
                # Scanned page fallback -> render at 150 DPI and send to Gemini Vision
                pix = page.get_pixmap(dpi=150)
                png_bytes = pix.tobytes("png")
                ocr_text = await llm_provider.extract_text_from_image(png_bytes, "image/png")
                pages.append(
                    ExtractedPageData(
                        page_number=page_num,
                        extraction_method="gemini_vision",
                        raw_text=ocr_text,
                        ocr_confidence=0.9 if len(ocr_text) >= 50 else 0.35,
                    )
                )
    finally:
        doc.close()

    return pages
