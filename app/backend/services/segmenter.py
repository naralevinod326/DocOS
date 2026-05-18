"""DocOS - Segmenter Service

Separates text from images/diagrams when they overlap.
"""

from typing import List, Dict, Any, Optional
from ..providers import get_best_provider
from ..core.logging import get_logger

logger = get_logger("segmenter")


class Segmenter:
    """Segments page elements to separate text from visual content."""

    async def segment_element(self, image_bytes: bytes, element_type: str,
                              bbox: List[float]) -> List[Dict[str, Any]]:
        """Try to segment an element into sub-components.
        For example, separate text labels from a diagram.
        Returns a list of sub-elements."""
        if element_type not in ("diagram", "image"):
            return []

        provider = get_best_provider()
        try:
            description = await provider.describe_image(image_bytes)
            # If the provider detects text in the image, create sub-elements
            if description and any(w in description.lower() for w in ["text", "label", "caption", "title"]):
                text = await provider.extract_text(image_bytes)
                if text.strip():
                    return [{
                        "type": "text",
                        "text": text.strip(),
                        "source": "segmented_from_image",
                        "confidence": 0.7,
                    }]
        except Exception as e:
            logger.error(f"Segmentation failed: {e}")

        return []
