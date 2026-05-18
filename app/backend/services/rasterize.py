"""DocOS - Page Rasterization Service

Converts PDF pages to high-quality images for visual analysis.
"""

import io
import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Tuple, Optional
from ..core.config import get_settings
from ..core.logging import get_logger
from ..storage.file_store import get_file_store
from ..storage.project_store import get_project_store

logger = get_logger("rasterize")


class PageRasterizer:
    """Rasterizes PDF pages to PNG images."""

    def __init__(self):
        self.settings = get_settings()
        self.file_store = get_file_store()
        self.project_store = get_project_store()

    async def rasterize_document(self, document_id: str, dpi: int = None) -> List[dict]:
        """Rasterize all pages of a document."""
        if dpi is None:
            dpi = self.settings.page_dpi

        scene = self.project_store.load_scene_graph(document_id)
        if not scene:
            raise ValueError(f"Document {document_id} not found")

        pdf_path = scene.metadata.get("pdf_path")
        if not pdf_path or not Path(pdf_path).exists():
            raise FileNotFoundError(f"PDF file not found for {document_id}")

        doc = fitz.open(pdf_path)
        results = []

        for page_idx in range(len(doc)):
            try:
                result = self._rasterize_page(doc, page_idx, document_id, dpi)
                results.append(result)

                # Update scene graph page info
                page = scene.get_page(page_idx)
                if page:
                    page.width = result["width"]
                    page.height = result["height"]
                    page.source_image = result["image_path"]
                    page.processing_status = "rasterized"
                    page.processing_progress = 20.0

            except Exception as e:
                logger.error(f"Failed to rasterize page {page_idx}: {e}")
                results.append({"page_index": page_idx, "error": str(e)})

        doc.close()
        self.project_store.save_scene_graph(document_id, scene)
        logger.info(f"Rasterized {len(results)} pages for document {document_id}")
        return results

    async def rasterize_single_page(self, document_id: str, page_index: int,
                                     dpi: int = None) -> dict:
        """Rasterize a single page."""
        if dpi is None:
            dpi = self.settings.page_dpi

        scene = self.project_store.load_scene_graph(document_id)
        if not scene:
            raise ValueError(f"Document {document_id} not found")

        pdf_path = scene.metadata.get("pdf_path")
        doc = fitz.open(pdf_path)

        if page_index >= len(doc):
            doc.close()
            raise ValueError(f"Page {page_index} out of range")

        result = self._rasterize_page(doc, page_index, document_id, dpi)
        doc.close()

        page = scene.get_page(page_index)
        if page:
            page.width = result["width"]
            page.height = result["height"]
            page.source_image = result["image_path"]
            page.processing_status = "rasterized"
            self.project_store.save_scene_graph(document_id, scene)

        return result

    def _rasterize_page(self, doc: fitz.Document, page_index: int,
                        document_id: str, dpi: int) -> dict:
        """Internal: rasterize one page to PNG."""
        page = doc[page_index]
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        img_bytes = pix.tobytes("png")
        img_path = self.file_store.save_page_image(document_id, page_index, img_bytes, "png")

        return {
            "page_index": page_index,
            "width": pix.width,
            "height": pix.height,
            "image_path": str(img_path),
            "size_bytes": len(img_bytes),
        }

    def get_page_image_bytes(self, document_id: str, page_index: int) -> Optional[bytes]:
        """Get raw image bytes for a rasterized page."""
        path = self.file_store.get_page_image_path(document_id, page_index)
        if path and path.exists():
            return path.read_bytes()
        return None
