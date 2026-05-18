"""DocOS - PDF Ingestion Service

Handles PDF file import, validation, and initial metadata extraction.
"""

import uuid
import fitz  # PyMuPDF
from pathlib import Path
from typing import Dict, Any, Optional
from ..core.logging import get_logger
from ..storage.file_store import get_file_store
from ..storage.project_store import get_project_store

logger = get_logger("pdf_ingest")


class PDFIngestor:
    """Handles PDF upload, validation, and project creation."""

    def __init__(self):
        self.file_store = get_file_store()
        self.project_store = get_project_store()

    async def ingest(self, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        """Ingest a PDF file: validate, save, create project, extract metadata."""
        doc_id = uuid.uuid4().hex[:12]

        # Save upload
        save_path = self.file_store.save_upload(f"{doc_id}_{filename}", file_bytes)

        # Open and validate PDF
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        except Exception as e:
            logger.error(f"Invalid PDF file {filename}: {e}")
            return {"success": False, "error": f"Invalid PDF: {str(e)}"}

        total_pages = len(doc)
        if total_pages == 0:
            doc.close()
            return {"success": False, "error": "PDF has no pages"}

        # Extract basic metadata
        meta = doc.metadata or {}
        page0 = doc[0]
        sample_width = int(page0.rect.width)
        sample_height = int(page0.rect.height)

        # Check if PDF has text (digital vs scanned)
        has_text = bool(page0.get_text().strip())

        doc.close()

        # Create project
        scene = self.project_store.create_project(doc_id, filename, total_pages)
        scene.metadata = {
            "pdf_path": str(save_path),
            "original_filename": filename,
            "has_digital_text": has_text,
            "pdf_metadata": {k: v for k, v in meta.items() if v},
            "sample_page_size": [sample_width, sample_height],
        }
        self.project_store.save_scene_graph(doc_id, scene)

        logger.info(f"Ingested PDF: {filename} -> {doc_id}, {total_pages} pages, digital_text={has_text}")

        return {
            "success": True,
            "document_id": doc_id,
            "filename": filename,
            "total_pages": total_pages,
            "has_digital_text": has_text,
        }

    def get_pdf_path(self, document_id: str) -> Optional[Path]:
        """Get the stored PDF path for a document."""
        scene = self.project_store.load_scene_graph(document_id)
        if scene and "pdf_path" in scene.metadata:
            return Path(scene.metadata["pdf_path"])
        return None
