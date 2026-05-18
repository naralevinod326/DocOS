"""DocOS - HTML Export Service

Exports document as HTML with absolute-positioned or layered reconstruction.
"""

from typing import Optional, List
from ..models.scene_graph import DocumentSceneGraph, PageScene, ElementType
from ..storage.file_store import get_file_store
from ..core.logging import get_logger

logger = get_logger("export_html")


class HTMLExporter:
    """Exports scene graph as structured HTML."""

    def __init__(self):
        self.file_store = get_file_store()

    def export(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> str:
        """Export document to HTML string."""
        pages_to_export = scene.pages if pages is None else [
            p for p in scene.pages if p.page_index in pages
        ]

        html_parts = [self._header(scene.filename)]

        for page in pages_to_export:
            html_parts.append(self._render_page(page, scene.document_id))

        html_parts.append(self._footer())
        return "\n".join(html_parts)

    def export_to_file(self, scene: DocumentSceneGraph, pages: Optional[List[int]] = None) -> str:
        """Export and save to file. Returns file path."""
        html = self.export(scene, pages)
        filename = f"{scene.filename.rsplit('.', 1)[0]}_export.html"
        path = self.file_store.save_export(scene.document_id, filename, html.encode("utf-8"))
        return str(path)

    def _header(self, title: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} - DocOS Export</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; }}
  .page-container {{
    position: relative; margin: 20px auto; background: white;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1); overflow: hidden;
  }}
  .page-bg {{ width: 100%; display: block; }}
  .element-overlay {{
    position: absolute; cursor: default;
  }}
  .element-text {{ color: #1a1a1a; line-height: 1.4; }}
  .element-formula {{ font-family: 'Times New Roman', serif; font-style: italic; }}
  table.element-table {{ border-collapse: collapse; width: 100%; }}
  table.element-table td, table.element-table th {{
    border: 1px solid #ccc; padding: 4px 8px; font-size: 12px;
  }}
  .page-divider {{ page-break-after: always; }}
</style>
</head>
<body>"""

    def _render_page(self, page: PageScene, doc_id: str) -> str:
        """Render a single page as positioned HTML."""
        parts = [f'<div class="page-container" style="width:{page.width}px; max-width:100%;">']

        # Base image layer
        img_b64 = self.file_store.get_page_image_base64(doc_id, page.page_index)
        if img_b64:
            parts.append(f'  <img class="page-bg" src="data:image/png;base64,{img_b64}" '
                         f'alt="Page {page.page_index + 1}" style="width:100%;">')

        # Element overlays
        scale = 1.0  # Will be adjusted by CSS max-width
        for elem in page.elements:
            if not elem.visible:
                continue
            parts.append(self._render_element(elem, page.width, page.height))

        parts.append('</div>')
        parts.append('<div class="page-divider"></div>')
        return "\n".join(parts)

    def _render_element(self, elem, page_width: int, page_height: int) -> str:
        """Render a single element as an overlay div."""
        bbox = elem.bbox
        left_pct = (bbox.x1 / page_width) * 100
        top_pct = (bbox.y1 / page_height) * 100
        width_pct = (bbox.width / page_width) * 100
        height_pct = (bbox.height / page_height) * 100

        text = elem.display_text
        style = f"left:{left_pct:.2f}%;top:{top_pct:.2f}%;width:{width_pct:.2f}%;height:{height_pct:.2f}%;"
        style += f"z-index:{elem.z_index};"

        if elem.style.font_size:
            style += f"font-size:{elem.style.font_size}px;"
        if elem.style.font_weight:
            style += f"font-weight:{elem.style.font_weight};"

        if elem.type == ElementType.TABLE and elem.table_data:
            return self._render_table(elem, style)
        elif elem.type == ElementType.FORMULA:
            latex = elem.latex or text
            return f'  <div class="element-overlay element-formula" style="{style}">{latex}</div>'
        elif elem.type in (ElementType.IMAGE, ElementType.DIAGRAM):
            crop_b64 = self.file_store.get_crop_base64("", 0, elem.id)  # Would need doc_id
            if crop_b64:
                return f'  <div class="element-overlay" style="{style}"><img src="data:image/png;base64,{crop_b64}" style="width:100%;height:100%;object-fit:contain;"></div>'
            return f'  <div class="element-overlay" style="{style}"><!-- {text} --></div>'
        else:
            return f'  <div class="element-overlay element-text" style="{style}">{text}</div>'

    def _render_table(self, elem, style: str) -> str:
        rows = elem.table_data
        html = f'  <div class="element-overlay" style="{style}"><table class="element-table">'
        for i, row in enumerate(rows):
            tag = "th" if i == 0 else "td"
            html += "<tr>" + "".join(f"<{tag}>{cell}</{tag}>" for cell in row) + "</tr>"
        html += "</table></div>"
        return html

    def _footer(self) -> str:
        return """</body>
</html>"""
