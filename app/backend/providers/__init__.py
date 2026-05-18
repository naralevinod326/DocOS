"""DocOS - AI Provider Package

Provider priority: Gemini VLM > Local VLM > Local OCR > Fallback
"""

from .base import BaseProvider, VLMResult, EditResult
from .gemini_provider import GeminiProvider
from .local_vlm_provider import LocalVLMProvider
from .local_ocr_provider import LocalOCRProvider
from .fallback_provider import FallbackProvider
from ..core.logging import get_logger

logger = get_logger("providers")

# Singleton instances
_gemini: GeminiProvider = None
_local_vlm: LocalVLMProvider = None
_local_ocr: LocalOCRProvider = None
_fallback: FallbackProvider = None


def get_gemini_provider() -> GeminiProvider:
    global _gemini
    if _gemini is None:
        _gemini = GeminiProvider()
    return _gemini


def get_local_vlm_provider() -> LocalVLMProvider:
    global _local_vlm
    if _local_vlm is None:
        _local_vlm = LocalVLMProvider()
    return _local_vlm


def get_local_ocr_provider() -> LocalOCRProvider:
    global _local_ocr
    if _local_ocr is None:
        _local_ocr = LocalOCRProvider()
    return _local_ocr


def get_fallback_provider() -> FallbackProvider:
    global _fallback
    if _fallback is None:
        _fallback = FallbackProvider()
    return _fallback


def get_best_provider() -> BaseProvider:
    """Return the best available provider."""
    gemini = get_gemini_provider()
    if gemini.is_available():
        return gemini
    local_vlm = get_local_vlm_provider()
    if local_vlm.is_available():
        return local_vlm
    local_ocr = get_local_ocr_provider()
    if local_ocr.is_available():
        return local_ocr
    return get_fallback_provider()
