"""DocOS - Gemini VLM Provider

Primary AI provider using Google Gemini API for document understanding,
OCR, layout detection, table/formula extraction, and AI editing.
Rotates across multiple API keys for rate limit management.
"""

import json
import base64
import time
import asyncio
from typing import List, Dict, Any, Optional
from .base import BaseProvider, VLMResult, EditResult
from ..core.config import get_settings
from ..core.logging import get_logger

logger = get_logger("gemini_provider")


class GeminiProvider(BaseProvider):
    """Google Gemini VLM provider with multi-key rotation."""

    def __init__(self):
        self.settings = get_settings()
        self._keys = self.settings.gemini_keys
        self._current_key_index = 0
        self._genai = None
        self._init_client()

    def _init_client(self):
        """Initialize the Gemini client."""
        if not self._keys:
            logger.warning("No Gemini API keys configured")
            return
        try:
            import google.generativeai as genai
            self._genai = genai
            genai.configure(api_key=self._keys[0])
            logger.info(f"Gemini provider initialized with {len(self._keys)} API keys")
        except ImportError:
            logger.error("google-generativeai package not installed")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}")

    def _rotate_key(self):
        """Rotate to next API key."""
        if len(self._keys) <= 1:
            return
        self._current_key_index = (self._current_key_index + 1) % len(self._keys)
        key = self._keys[self._current_key_index]
        self._genai.configure(api_key=key)
        logger.info(f"Rotated to Gemini API key {self._current_key_index + 1}")

    async def _call_gemini(self, prompt: str, image_bytes: Optional[bytes] = None,
                           max_retries: int = 3) -> Optional[str]:
        """Call Gemini API with retry and key rotation."""
        if not self._genai:
            return None

        for attempt in range(max_retries):
            try:
                model = self._genai.GenerativeModel("gemini-2.0-flash")

                if image_bytes:
                    image_part = {
                        "mime_type": "image/png",
                        "data": image_bytes
                    }
                    response = await asyncio.to_thread(
                        model.generate_content, [prompt, image_part]
                    )
                else:
                    response = await asyncio.to_thread(
                        model.generate_content, prompt
                    )

                if response and response.text:
                    return response.text

            except Exception as e:
                error_str = str(e).lower()
                if "quota" in error_str or "rate" in error_str or "429" in error_str:
                    logger.warning(f"Rate limited on key {self._current_key_index + 1}, rotating...")
                    self._rotate_key()
                    await asyncio.sleep(1)
                elif "safety" in error_str:
                    logger.warning(f"Safety filter triggered: {e}")
                    return None
                else:
                    logger.error(f"Gemini API error (attempt {attempt + 1}): {e}")
                    if attempt < max_retries - 1:
                        self._rotate_key()
                        await asyncio.sleep(2)
        return None

    @property
    def name(self) -> str:
        return "gemini"

    def is_available(self) -> bool:
        return self._genai is not None and len(self._keys) > 0

    async def analyze_page(self, image_bytes: bytes, page_width: int, page_height: int,
                           hints: Optional[Dict[str, Any]] = None) -> VLMResult:
        """Analyze a full page image using Gemini VLM."""
        prompt = f"""You are a document analysis AI. Analyze this document page image ({page_width}x{page_height} pixels).

Detect ALL elements on the page and return a JSON array. Each element must have:
- "type": one of "text", "image", "table", "formula", "diagram", "shape", "handwriting", "stamp"
- "bbox": [x1, y1, x2, y2] in pixel coordinates (top-left origin, relative to {page_width}x{page_height})
- "text": extracted text content (empty string for non-text elements)
- "confidence": float 0-1 indicating detection confidence
- "latex": LaTeX representation if it's a formula (null otherwise)
- "style": object with "font_size" (approximate), "font_weight" ("normal" or "bold"), "text_align" ("left", "center", "right")

Rules:
- Detect EVERY text block, image, table, formula, diagram separately
- For text, extract the actual text content accurately  
- For tables, set type to "table" and put cell data in text as pipe-separated rows
- For formulas/equations, set type to "formula" and include LaTeX in "latex" field
- For images/diagrams/figures, set type to "image" or "diagram" with descriptive text
- Bounding boxes must be accurate pixel coordinates
- Group related text lines into logical text blocks (paragraphs, headings)
- Identify headings (larger font) separately from body text

Return ONLY a valid JSON array, no markdown formatting, no code fences. Example:
[{{"type":"text","bbox":[100,50,800,120],"text":"Chapter 1: Introduction","confidence":0.95,"latex":null,"style":{{"font_size":24,"font_weight":"bold","text_align":"left"}}}}]"""

        result_text = await self._call_gemini(prompt, image_bytes)

        if not result_text:
            return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

        try:
            # Clean response - remove markdown fences if present
            cleaned = result_text.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()

            elements = json.loads(cleaned)
            if not isinstance(elements, list):
                elements = [elements]

            # Validate and normalize elements
            valid_elements = []
            for i, elem in enumerate(elements):
                if not isinstance(elem, dict):
                    continue
                bbox = elem.get("bbox", [0, 0, 100, 100])
                if len(bbox) != 4:
                    continue
                # Clamp bbox to page dimensions
                bbox = [
                    max(0, min(float(bbox[0]), page_width)),
                    max(0, min(float(bbox[1]), page_height)),
                    max(0, min(float(bbox[2]), page_width)),
                    max(0, min(float(bbox[3]), page_height)),
                ]
                if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
                    continue

                valid_elements.append({
                    "type": elem.get("type", "text"),
                    "bbox": bbox,
                    "text": elem.get("text", ""),
                    "confidence": float(elem.get("confidence", 0.85)),
                    "latex": elem.get("latex"),
                    "style": elem.get("style", {}),
                })

            avg_conf = sum(e.get("confidence", 0) for e in valid_elements) / max(len(valid_elements), 1)
            return VLMResult(
                elements=valid_elements,
                confidence=avg_conf,
                provider_name=self.name,
                model_name="gemini-2.0-flash"
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            logger.debug(f"Raw response: {result_text[:500]}")
            return VLMResult(elements=[], confidence=0.0, provider_name=self.name)

    async def extract_text(self, image_bytes: bytes,
                           region: Optional[List[float]] = None) -> str:
        """Extract text from an image region using Gemini."""
        prompt = "Extract ALL text from this image exactly as written. Preserve line breaks and formatting. Return only the extracted text, nothing else."
        if region:
            prompt += f"\nFocus on the region at coordinates [{region[0]:.0f}, {region[1]:.0f}, {region[2]:.0f}, {region[3]:.0f}]."

        result = await self._call_gemini(prompt, image_bytes)
        return result.strip() if result else ""

    async def edit_text(self, original_text: str, command: str,
                        context: Optional[Dict[str, Any]] = None) -> EditResult:
        """Apply a natural-language edit command to text using Gemini."""
        prompt = f"""You are a document editing AI. Apply the following command to the given text.

Original text:
\"\"\"{original_text}\"\"\"

Command: {command}

Rules:
- Apply the command precisely
- Preserve formatting and structure as much as possible
- Return ONLY the edited text, nothing else
- If the command says to remove text, return empty string
- If the command says to translate, translate accurately
- If the command says to simplify, make it simpler while keeping meaning
- Do not add explanations or metadata"""

        if context:
            prompt += f"\nAdditional context: {json.dumps(context)}"

        result = await self._call_gemini(prompt)

        if result is not None:
            return EditResult(
                success=True,
                original_text=original_text,
                edited_text=result.strip(),
                action_type="ai_edit",
                provider_name=self.name
            )
        return EditResult(
            success=False,
            original_text=original_text,
            edited_text=original_text,
            action_type="ai_edit",
            provider_name=self.name
        )

    async def detect_layout(self, image_bytes: bytes, page_width: int,
                            page_height: int) -> List[Dict[str, Any]]:
        """Detect layout regions using Gemini."""
        prompt = f"""Analyze the layout of this document page ({page_width}x{page_height} pixels).
Identify all distinct regions and their types. Return a JSON array where each region has:
- "type": one of "header", "body_text", "image", "table", "formula", "footer", "sidebar", "caption", "page_number"
- "bbox": [x1, y1, x2, y2] in pixel coordinates

Return ONLY valid JSON array, no markdown."""

        result = await self._call_gemini(prompt, image_bytes)
        if not result:
            return []
        try:
            cleaned = result.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            regions = json.loads(cleaned)
            return regions if isinstance(regions, list) else []
        except:
            return []

    async def extract_table(self, image_bytes: bytes) -> Optional[List[List[str]]]:
        """Extract table data from an image using Gemini."""
        prompt = """Extract the table from this image. Return a JSON 2D array where each inner array is a row of cells.
Example: [["Header1","Header2"],["Cell1","Cell2"]]
Return ONLY the JSON array, no markdown."""

        result = await self._call_gemini(prompt, image_bytes)
        if not result:
            return None
        try:
            cleaned = result.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            data = json.loads(cleaned)
            return data if isinstance(data, list) else None
        except:
            return None

    async def extract_formula(self, image_bytes: bytes) -> Optional[str]:
        """Extract LaTeX from a formula image using Gemini."""
        prompt = "Extract the mathematical formula/equation from this image and return it as LaTeX. Return ONLY the LaTeX code, no markdown, no dollar signs wrapping."
        result = await self._call_gemini(prompt, image_bytes)
        return result.strip() if result else None

    async def describe_image(self, image_bytes: bytes) -> str:
        """Describe image contents using Gemini."""
        prompt = "Describe what this image shows in one or two sentences. Be specific about any text, diagrams, charts, or visual elements visible."
        result = await self._call_gemini(prompt, image_bytes)
        return result.strip() if result else "Image content"
