"""DocOS - DOCX Export Service

Exports document as DOCX preserving paragraphs, tables, headings, lists, and images.
"""

import io
import base64
from typing import Optional, List
from pathlib import Path
from docx import Document as DocxDocument
from docx.shared import Inches, Pt, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from ..models.scene_graph import DocumentSceneGraph, PageScene, DocumentElement, ElementType
from ..storage.file_store import get_file_store
from ..core.logging import get_logger

logger = get_logger("export_docx")


def _safe_xml_char(text: str) -> str:
    """Remove characters invalid in XML."""
    return "".join(c for c in text if c == '\n' or c == '\r' or c == '\t' or
                   ('\x20' <= c <= '\uD7FF') or ('\uE000' <= c <= '\uFFFD'))


class DOCXExporter:
    """Exports scene graph as DOCX."""

    def __init__(self):
        self.file_store = get_file_store()

    def export(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> bytes:
        """Export document to DOCX bytes."""
        doc = DocxDocument()

        # Set default font
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)

        pages_to_export = scene.pages if pages is None else [
            p for p in scene.pages if p.page_index in pages
        ]

        for page_idx, page in enumerate(pages_to_export):
            if page_idx > 0:
                doc.add_page_break()
            self._render_page(doc, page, scene.document_id)

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    def export_to_file(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> str:
        """Export and save to file."""
        docx_bytes = self.export(scene, pages)
        filename = f"{scene.filename.rsplit('.', 1)[0]}_export.docx"
        path = self.file_store.save_export(scene.document_id, filename, docx_bytes)
        return str(path)

    def _render_page(self, doc: DocxDocument, page: PageScene, doc_id: str):
        """Render a page's elements into the DOCX."""
        # Sort elements by vertical position (top to bottom)
        sorted_elements = sorted(
            [e for e in page.elements if e.visible],
            key=lambda e: (e.bbox.y1, e.bbox.x1)
        )

        for elem in sorted_elements:
            self._render_element(doc, elem, doc_id, page.page_index)

    def _render_element(self, doc: DocxDocument, elem: DocumentElement,
                        doc_id: str, page_index: int):
        """Render a single element into the DOCX."""
        text = _safe_xml_char(elem.display_text)

        if elem.type == ElementType.TABLE and elem.table_data:
            self._render_table(doc, elem)
        elif elem.type == ElementType.FORMULA:
            latex = elem.latex or text
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(_safe_xml_char(latex))
            run.font.name = 'Cambria Math'
            run.font.size = Pt(12)
            run.italic = True
        elif elem.type in (ElementType.IMAGE, ElementType.DIAGRAM):
            self._render_image(doc, elem, doc_id, page_index)
        else:
            if not text.strip():
                return
            # Determine if heading
            is_heading = (elem.style.font_weight == "bold" and
                          elem.style.font_size and elem.style.font_size > 16)
            if is_heading:
                doc.add_heading(text, level=2)
            else:
                p = doc.add_paragraph(text)
                if elem.style.font_weight == "bold":
                    for run in p.runs:
                        run.bold = True
                if elem.style.text_align == "center":
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif elem.style.text_align == "right":
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    def _render_table(self, doc: DocxDocument, elem: DocumentElement):
        """Render a table element."""
        data = elem.table_data
        if not data or not data[0]:
            return
        rows = len(data)
        cols = max(len(r) for r in data)
        table = doc.add_table(rows=rows, cols=cols, style='Table Grid')

        for i, row in enumerate(data):
            for j, cell in enumerate(row):
                if j < cols:
                    table.cell(i, j).text = _safe_xml_char(str(cell))

    def _render_image(self, doc: DocxDocument, elem: DocumentElement,
                      doc_id: str, page_index: int):
        """Render an image element."""
        # Try to get the crop image
        crop_b64 = self.file_store.get_crop_base64(doc_id, page_index, elem.id)
        if crop_b64:
            try:
                img_bytes = base64.b64decode(crop_b64)
                img_stream = io.BytesIO(img_bytes)
                width = min(elem.bbox.width / 96.0, 6.0)  # Max 6 inches
                doc.add_picture(img_stream, width=Inches(width))
            except Exception as e:
                logger.warning(f"Failed to add image to DOCX: {e}")
                doc.add_paragraph(f"[Image: {elem.display_text}]")
        else:
            doc.add_paragraph(f"[Image: {elem.display_text}]")
