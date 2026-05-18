"""DocOS - Local OCR Provider

Uses PyMuPDF's built-in text extraction for digital PDFs.
This is a zero-dependency fallback that works without any AI models.
"""

from typing import List, Dict, Any, Optional
from .base import BaseProvider, VLMResult, EditResult
from ..core.logging import get_logger

logger = get_logger("local_ocr_provider")


class LocalOCRProvider(BaseProvider):
    """OCR provider using PyMuPDF's built-in text extraction for digital PDFs."""

    @property
    def name(self) -> str:
        return "local_ocr"

    def is_available(self) -> bool:
        try:
            import fitz
            return True
        except ImportError:
            return False

    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        """For local OCR, we extract text blocks from the PDF directly using PyMuPDF.
        This is called with special hints containing pdf_path and page_index."""
        if not hints or "pdf_path" not in hints:
            return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

        try:
            import fitz
            doc = fitz.open(hints["pdf_path"])
            page_idx = hints.get("page_index", 0)
            if page_idx >= len(doc):
                return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

            page = doc[page_idx]
            blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

            elements = []
            scale_x = page_width / page.rect.width if page.rect.width > 0 else 1
            scale_y = page_height / page.rect.height if page.rect.height > 0 else 1

            for block in blocks:
                if block["type"] == 0:  # Text block
                    bbox = block["bbox"]
                    text_lines = []
                    max_font_size = 0
                    is_bold = False

                    for line in block.get("lines", []):
                        line_text = ""
                        for span in line.get("spans", []):
                            line_text += span.get("text", "")
                            fs = span.get("size", 12)
                            if fs > max_font_size:
                                max_font_size = fs
                            if "bold" in span.get("font", "").lower():
                                is_bold = True
                        text_lines.append(line_text)

                    full_text = "\n".join(text_lines).strip()
                    if not full_text:
                        continue

                    elements.append({
                        "type": "text",
                        "bbox": [
                            bbox[0] * scale_x, bbox[1] * scale_y,
                            bbox[2] * scale_x, bbox[3] * scale_y
                        ],
                        "text": full_text,
                        "confidence": 0.95,  # High confidence for digital text
                        "latex": None,
                        "style": {
                            "font_size": max_font_size * scale_x,
                            "font_weight": "bold" if is_bold else "normal",
                            "text_align": "left"
                        },
                    })
                elif block["type"] == 1:  # Image block
                    bbox = block["bbox"]
                    elements.append({
                        "type": "image",
                        "bbox": [
                            bbox[0] * scale_x, bbox[1] * scale_y,
                            bbox[2] * scale_x, bbox[3] * scale_y
                        ],
                        "text": "[Embedded image]",
                        "confidence": 0.9,
                        "latex": None,
                        "style": {},
                    })

            doc.close()

            avg_conf = sum(e.get("confidence", 0) for e in elements) / max(len(elements), 1)
            logger.info(f"Local OCR extracted {len(elements)} elements from page {page_idx}")
            return VLMResult(
                elements=elements,
                confidence=avg_conf,
                provider_name=self.name,
                model_name="pymupdf"
            )

        except Exception as e:
            logger.error(f"Local OCR failed: {e}")
            return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

    async def extract_text(self, image_bytes: bytes,
                           region: Optional[List[float]] = None) -> str:
        return ""

    async def edit_text(self, original_text: str, command: str,
                        context: Optional[Dict[str, Any]] = None) -> EditResult:
        return EditResult(success=False, original_text=original_text,
                          edited_text=original_text, provider_name=self.name)
