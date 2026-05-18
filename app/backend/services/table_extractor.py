"""DocOS - Table Extractor Service

Extracts structured table data from table regions using the best provider.
"""

from typing import List, Optional
from ..providers import get_best_provider, get_fallback_provider
from ..core.logging import get_logger

logger = get_logger("table_extractor")


class TableExtractor:
    """Extracts table data from image regions."""

    async def extract(self, image_bytes: bytes) -> Optional[List[List[str]]]:
        """Extract table data as a 2D array of strings."""
        provider = get_best_provider()
        try:
            result = await provider.extract_table(image_bytes)
            if result:
                logger.info(f"Table extracted: {len(result)} rows via {provider.name}")
                return result
        except Exception as e:
            logger.error(f"Table extraction failed: {e}")

        return await get_fallback_provider().extract_table(image_bytes)
