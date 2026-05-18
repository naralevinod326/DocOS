"""DocOS - Formula Extractor Service

Extracts LaTeX from formula/equation regions.
"""

from typing import Optional
from ..providers import get_best_provider, get_fallback_provider
from ..core.logging import get_logger

logger = get_logger("formula_extractor")


class FormulaExtractor:
    """Extracts LaTeX representations from formula images."""

    async def extract(self, image_bytes: bytes) -> Optional[str]:
        """Extract LaTeX from a formula image region."""
        provider = get_best_provider()
        try:
            result = await provider.extract_formula(image_bytes)
            if result:
                logger.info(f"Formula extracted via {provider.name}")
                return result
        except Exception as e:
            logger.error(f"Formula extraction failed: {e}")

        return await get_fallback_provider().extract_formula(image_bytes)
