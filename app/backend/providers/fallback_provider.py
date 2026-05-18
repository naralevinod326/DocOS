"""DocOS - Fallback Provider

Returns realistic mock/stub results when no AI provider is available.
Keeps the app fully functional in demo mode.
"""

import uuid
import random
from typing import List, Dict, Any, Optional
from .base import BaseProvider, VLMResult, EditResult
from ..core.logging import get_logger

logger = get_logger("fallback_provider")


class FallbackProvider(BaseProvider):
    """Fallback provider that returns mock results for demo mode."""

    @property
    def name(self) -> str:
        return "fallback"

    def is_available(self) -> bool:
        return True  # Always available

    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        """Generate mock layout detection elements."""
        elements = []
        # Create a header region
        elements.append({
            "type": "text",
            "bbox": [page_width * 0.1, page_height * 0.02, page_width * 0.9, page_height * 0.06],
            "text": "[Header - OCR pending: AI provider not configured]",
            "confidence": 0.3,
            "latex": None,
            "style": {"font_size": 20, "font_weight": "bold", "text_align": "center"},
        })
        # Body text regions
        for i in range(3):
            y_start = page_height * (0.1 + i * 0.25)
            elements.append({
                "type": "text",
                "bbox": [page_width * 0.1, y_start, page_width * 0.9, y_start + page_height * 0.2],
                "text": f"[Text block {i+1} - OCR pending: configure Gemini API keys to extract actual content]",
                "confidence": 0.3,
                "latex": None,
                "style": {"font_size": 12, "font_weight": "normal", "text_align": "left"},
            })
        # Footer
        elements.append({
            "type": "text",
            "bbox": [page_width * 0.3, page_height * 0.95, page_width * 0.7, page_height * 0.98],
            "text": "[Page footer - OCR pending]",
            "confidence": 0.3,
            "latex": None,
            "style": {"font_size": 10, "font_weight": "normal", "text_align": "center"},
        })

        logger.info("Fallback provider: generated mock page analysis")
        return VLMResult(
            elements=elements,
            confidence=0.3,
            provider_name=self.name,
            model_name="mock"
        )

    async def extract_text(self, image_bytes: bytes,
                           region: Optional[List[float]] = None) -> str:
        return "[Text extraction requires AI provider. Configure Gemini API keys in .env]"

    async def edit_text(self, original_text: str, command: str,
                        context: Optional[Dict[str, Any]] = None) -> EditResult:
        """Apply basic text edits without AI."""
        command_lower = command.lower().strip()

        # Handle basic commands without AI
        if any(w in command_lower for w in ["remove", "delete", "clear"]):
            return EditResult(
                success=True,
                original_text=original_text,
                edited_text="",
                action_type="remove",
                provider_name=self.name,
            )

        if command_lower.startswith("replace") and " with " in command_lower:
            parts = command_lower.split(" with ", 1)
            old = parts[0].replace("replace ", "").replace('"', '').replace("'", "").strip()
            new = parts[1].replace('"', '').replace("'", "").strip()
            edited = original_text.replace(old, new)
            return EditResult(
                success=True,
                original_text=original_text,
                edited_text=edited,
                action_type="replace",
                provider_name=self.name,
            )

        return EditResult(
            success=False,
            original_text=original_text,
            edited_text=original_text,
            action_type="unsupported",
            provider_name=self.name,
            metadata={"message": "AI provider not available. Only basic remove/replace commands work in fallback mode."}
        )

    async def detect_layout(self, image_bytes: bytes, page_width: int,
                            page_height: int) -> List[Dict[str, Any]]:
        """Return basic single-region layout."""
        return [{
            "type": "body_text",
            "bbox": [page_width * 0.05, page_height * 0.05, page_width * 0.95, page_height * 0.95]
        }]

    async def extract_table(self, image_bytes: bytes) -> Optional[List[List[str]]]:
        return [["[Table extraction requires AI provider]"]]

    async def extract_formula(self, image_bytes: bytes) -> Optional[str]:
        return r"\text{[Formula extraction requires AI provider]}"

    async def describe_image(self, image_bytes: bytes) -> str:
        return "[Image description requires AI provider. Configure Gemini API keys.]"
