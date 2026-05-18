"""DocOS - PDF Export Service

Exports document as PDF with layered representation.
Uses ReportLab for PDF generation with text overlays on source images.
"""

import io
import base64
from typing import Optional, List
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.utils import ImageReader
from PIL import Image
from ..models.scene_graph import DocumentSceneGraph, PageScene, DocumentElement, ElementType
from ..storage.file_store import get_file_store
from ..core.logging import get_logger

logger = get_logger("export_pdf")


class PDFExporter:
    """Exports scene graph as PDF with layered overlays."""

    def __init__(self):
        self.file_store = get_file_store()

    def export(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> bytes:
        """Export document to PDF bytes."""
        buf = io.BytesIO()
        pages_to_export = scene.pages if pages is None else [
            p for p in scene.pages if p.page_index in pages
        ]

        if not pages_to_export:
            return b""

        # Use first page dimensions as default
        first_page = pages_to_export[0]
        page_w = first_page.width or 595  # A4 width in points approx
        page_h = first_page.height or 842

        c = rl_canvas.Canvas(buf)

        for page in pages_to_export:
            self._render_page(c, page, scene.document_id)
            c.showPage()

        c.save()
        return buf.getvalue()

    def export_to_file(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> str:
        """Export and save to file."""
        pdf_bytes = self.export(scene, pages)
        filename = f"{scene.filename.rsplit('.', 1)[0]}_export.pdf"
        path = self.file_store.save_export(scene.document_id, filename, pdf_bytes)
        return str(path)

    def _render_page(self, c: rl_canvas.Canvas, page: PageScene, doc_id: str):
        """Render a page with base image and text overlays."""
        # Set page size based on source dimensions
        # Convert pixels to points (72 dpi)
        scale = 72.0 / 200.0  # Our DPI / PDF points per inch
        page_w_pts = page.width * scale if page.width else 595
        page_h_pts = page.height * scale if page.height else 842
        c.setPageSize((page_w_pts, page_h_pts))

        # Draw base page image
        img_b64 = self.file_store.get_page_image_base64(doc_id, page.page_index)
        if img_b64:
            try:
                img_bytes = base64.b64decode(img_b64)
                img = Image.open(io.BytesIO(img_bytes))
                img_reader = ImageReader(img)
                c.drawImage(img_reader, 0, 0, width=page_w_pts, height=page_h_pts)
            except Exception as e:
                logger.warning(f"Failed to draw page image: {e}")

        # Draw text overlays (invisible text layer for selectability)
        for elem in page.elements:
            if not elem.visible or not elem.text:
                continue
            if elem.type in (ElementType.IMAGE, ElementType.DIAGRAM):
                continue

            text = elem.display_text
            if not text.strip():
                continue

            # Convert bbox from pixel coords to PDF points
            x = elem.bbox.x1 * scale
            y = page_h_pts - (elem.bbox.y2 * scale)  # PDF y is bottom-up
            font_size = elem.style.font_size * scale if elem.style.font_size else 10

            try:
                c.setFont("Helvetica", max(6, min(font_size, 72)))
                # Draw as transparent text overlay (for text selection in PDF viewers)
                c.setFillAlpha(0.01)  # Nearly invisible
                lines = text.split('\n')
                for i, line in enumerate(lines):
                    if line.strip():
                        c.drawString(x, y - (i * font_size * 1.2), line)
                c.setFillAlpha(1.0)
            except Exception as e:
                logger.debug(f"Skipped text overlay: {e}")
