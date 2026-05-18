"""DocOS - Local VLM Provider Stub

Interface for local open-source VLMs (e.g., Florence-2, Qwen-VL, InternVL).
On Colab, these models can be downloaded and run on GPU.
This stub provides the interface; actual model loading happens when available.
"""

from typing import List, Dict, Any, Optional
from .base import BaseProvider, VLMResult, EditResult
from ..core.logging import get_logger

logger = get_logger("local_vlm_provider")


class LocalVLMProvider(BaseProvider):
    """Provider for locally-run open-source VLMs."""

    def __init__(self):
        self._model = None
        self._model_name = "none"

    @property
    def name(self) -> str:
        return "local_vlm"

    def is_available(self) -> bool:
        return self._model is not None

    def load_model(self, model_name: str = "florence-2"):
        """Load a local VLM. Called explicitly when GPU is available."""
        try:
            # This will be implemented when running on Colab with GPU
            # For now, stays unloaded and falls back to Gemini or fallback
            logger.info(f"Local VLM model loading not yet implemented: {model_name}")
            self._model_name = model_name
        except Exception as e:
            logger.error(f"Failed to load local VLM: {e}")

    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        if not self.is_available():
            return VLMResult(elements=[], confidence=0.0, provider_name=self.name)
        # Placeholder for actual local VLM inference
        return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

    async def extract_text(self, image_bytes: bytes,
                           region: Optional[List[float]] = None) -> str:
        return ""

    async def edit_text(self, original_text: str, command: str,
                        context: Optional[Dict[str, Any]] = None) -> EditResult:
        return EditResult(success=False, original_text=original_text,
                          edited_text=original_text, provider_name=self.name)
