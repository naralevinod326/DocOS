"""DocOS - OCR Router

Routes OCR requests to the best available provider based on content type:
- Digital text -> PyMuPDF extraction
- Scanned pages -> Gemini VLM
- Math -> Formula extractor
- Tables -> Table extractor
- Low quality -> Fallback provider
"""

from typing import Dict, Any, Optional, List
from ..providers import (
    get_gemini_provider, get_local_ocr_provider,
    get_fallback_provider, get_best_provider
)
from ..providers.base import VLMResult
from ..core.logging import get_logger

logger = get_logger("ocr_router")


class OCRRouter:
    """Routes OCR/extraction requests to the appropriate provider."""

    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        """Route page analysis to the best provider.
        
        Routing logic:
        1. If hints indicate digital PDF -> try local OCR (PyMuPDF) first
        2. For all pages -> try Gemini VLM for full visual understanding
        3. Fallback -> mock results
        """
        hints = hints or {}
        has_digital_text = hints.get("has_digital_text", False)

        # For digital PDFs, try PyMuPDF extraction first
        if has_digital_text and hints.get("pdf_path"):
            local_ocr = get_local_ocr_provider()
            if local_ocr.is_available():
                result = await local_ocr.analyze_page(image_bytes, page_width, page_height, hints)
                if result.elements and result.confidence > 0.7:
                    logger.info(f"Local OCR succeeded with {len(result.elements)} elements")
                    # Still try Gemini for enhancement if available
                    gemini = get_gemini_provider()
                    if gemini.is_available():
                        try:
                            gemini_result = await gemini.analyze_page(image_bytes, page_width, page_height, hints)
                            if gemini_result.elements and gemini_result.confidence > result.confidence:
                                logger.info(f"Gemini enhancement improved results: {len(gemini_result.elements)} elements")
                                return gemini_result
                        except Exception as e:
                            logger.warning(f"Gemini enhancement failed, using local OCR: {e}")
                    return result

        # Try Gemini VLM (primary provider for visual understanding)
        gemini = get_gemini_provider()
        if gemini.is_available():
            try:
                result = await gemini.analyze_page(image_bytes, page_width, page_height, hints)
                if result.elements:
                    logger.info(f"Gemini VLM analysis: {len(result.elements)} elements, conf={result.confidence:.2f}")
                    return result
            except Exception as e:
                logger.error(f"Gemini VLM analysis failed: {e}")

        # Last resort: fallback provider
        fallback = get_fallback_provider()
        result = await fallback.analyze_page(image_bytes, page_width, page_height, hints)
        logger.warning("Using fallback provider for page analysis")
        return result

    async def extract_text_from_region(self, image_bytes: bytes,
                                       region: Optional[List[float]] = None) -> str:
        """Extract text from an image region."""
        provider = get_best_provider()
        try:
            return await provider.extract_text(image_bytes, region)
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            return ""
