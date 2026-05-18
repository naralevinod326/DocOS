"""DocOS - Base AI Provider Interface

All AI providers (Gemini, local VLM, local OCR, fallback) implement this interface.
The router picks the right provider based on content type and availability.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class VLMResult:
    """Result from a VLM/OCR provider."""
    elements: List[Dict[str, Any]]  # Detected elements with type, bbox, text, etc.
    raw_text: str = ""
    confidence: float = 0.0
    provider_name: str = ""
    model_name: str = ""
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class EditResult:
    """Result from an AI edit operation."""
    success: bool
    original_text: str = ""
    edited_text: str = ""
    action_type: str = ""
    provider_name: str = ""
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseProvider(ABC):
    """Abstract base for all AI providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name identifier."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this provider is ready to use."""
        pass

    @abstractmethod
    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        """Analyze a full page image and return detected elements."""
        pass

    @abstractmethod
    async def extract_text(self, image_bytes: bytes,
                           region: Optional[List[float]] = None) -> str:
        """Extract text from an image or image region."""
        pass

    @abstractmethod
    async def edit_text(self, original_text: str, command: str,
                        context: Optional[Dict[str, Any]] = None) -> EditResult:
        """Apply a natural-language edit command to text."""
        pass

    async def detect_layout(self, image_bytes: bytes, page_width: int,
                            page_height: int) -> List[Dict[str, Any]]:
        """Detect layout regions in a page image. Returns list of regions with type and bbox."""
        return []

    async def extract_table(self, image_bytes: bytes) -> Optional[List[List[str]]]:
        """Extract table data from an image region."""
        return None

    async def extract_formula(self, image_bytes: bytes) -> Optional[str]:
        """Extract LaTeX from a formula image region."""
        return None

    async def describe_image(self, image_bytes: bytes) -> str:
        """Describe the contents of an image."""
        return ""
