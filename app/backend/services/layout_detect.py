"""DocOS - Layout Detection Service

Detects page layout regions (text blocks, images, tables, etc.)
using the best available provider.
"""

from typing import List, Dict, Any, Optional
from ..providers import get_best_provider, get_gemini_provider, get_fallback_provider
from ..core.logging import get_logger

logger = get_logger("layout_detect")


class LayoutDetector:
    """Detects layout regions on a document page."""

    async def detect(self, image_bytes: bytes, page_width: int, page_height: int,
                     hints: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Detect layout regions on a page image."""
        provider = get_best_provider()

        try:
            regions = await provider.detect_layout(image_bytes, page_width, page_height)
            if regions:
                logger.info(f"Layout detection found {len(regions)} regions via {provider.name}")
                return regions
        except Exception as e:
            logger.error(f"Layout detection failed with {provider.name}: {e}")

        # Fallback: return full page as single region
        fallback = get_fallback_provider()
        return await fallback.detect_layout(image_bytes, page_width, page_height)
