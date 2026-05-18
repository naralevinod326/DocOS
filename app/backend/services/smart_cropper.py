"""DocOS - Smart Cropper Service

Isolates actual image/figure regions from a page.
Preserves original crops instead of redrawing.
Separates embedded text from figures when possible.
"""

import io
from typing import Optional, Tuple, List
from PIL import Image
from ..core.logging import get_logger
from ..storage.file_store import get_file_store

logger = get_logger("smart_cropper")


class SmartCropper:
    """Crops and isolates visual elements from document pages."""

    def __init__(self):
        self.file_store = get_file_store()

    def crop_element(self, page_image_bytes: bytes, bbox: List[float],
                     padding: int = 5) -> bytes:
        """Crop an element from a page image using its bounding box."""
        img = Image.open(io.BytesIO(page_image_bytes))
        x1 = max(0, int(bbox[0]) - padding)
        y1 = max(0, int(bbox[1]) - padding)
        x2 = min(img.width, int(bbox[2]) + padding)
        y2 = min(img.height, int(bbox[3]) + padding)

        cropped = img.crop((x1, y1, x2, y2))
        buf = io.BytesIO()
        cropped.save(buf, format="PNG")
        return buf.getvalue()

    def save_element_crop(self, doc_id: str, page_index: int, element_id: str,
                          page_image_bytes: bytes, bbox: List[float]) -> str:
        """Crop and save an element's image."""
        crop_bytes = self.crop_element(page_image_bytes, bbox)
        path = self.file_store.save_element_crop(doc_id, page_index, element_id, crop_bytes)
        return str(path)

    def isolate_figure(self, page_image_bytes: bytes, bbox: List[float],
                       margin_percent: float = 0.02) -> bytes:
        """Isolate a figure/image region with smart margins.
        Adds a small margin to ensure the full figure is captured."""
        img = Image.open(io.BytesIO(page_image_bytes))
        margin_x = int(img.width * margin_percent)
        margin_y = int(img.height * margin_percent)

        x1 = max(0, int(bbox[0]) - margin_x)
        y1 = max(0, int(bbox[1]) - margin_y)
        x2 = min(img.width, int(bbox[2]) + margin_x)
        y2 = min(img.height, int(bbox[3]) + margin_y)

        cropped = img.crop((x1, y1, x2, y2))
        buf = io.BytesIO()
        cropped.save(buf, format="PNG", optimize=True)
        return buf.getvalue()

    def replace_region(self, page_image_bytes: bytes, bbox: List[float],
                       replacement_image_bytes: bytes) -> bytes:
        """Replace a region in the page image with another image."""
        page_img = Image.open(io.BytesIO(page_image_bytes))
        replacement = Image.open(io.BytesIO(replacement_image_bytes))

        x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
        target_w = x2 - x1
        target_h = y2 - y1

        replacement = replacement.resize((target_w, target_h), Image.LANCZOS)
        page_img.paste(replacement, (x1, y1))

        buf = io.BytesIO()
        page_img.save(buf, format="PNG")
        return buf.getvalue()

    def mask_region(self, page_image_bytes: bytes, bbox: List[float],
                    fill_color: Tuple[int, int, int] = (255, 255, 255)) -> bytes:
        """Mask/erase a region by filling it with a solid color."""
        img = Image.open(io.BytesIO(page_image_bytes))
        x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])

        for x in range(x1, min(x2, img.width)):
            for y in range(y1, min(y2, img.height)):
                img.putpixel((x, y), fill_color)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
