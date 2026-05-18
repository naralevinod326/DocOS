"""DocOS - Scene Builder Service

Orchestrates the full page analysis pipeline:
PDF page -> rasterize -> analyze (OCR/VLM) -> build scene graph elements.

This is the core pipeline controller.
"""

import uuid
from typing import Dict, Any, Optional, List
from ..models.scene_graph import (
    DocumentSceneGraph, PageScene, DocumentElement,
    ElementType, BBox, StyleMetadata
)
from ..storage.project_store import get_project_store
from ..storage.file_store import get_file_store
from ..services.rasterize import PageRasterizer
from ..services.ocr_router import OCRRouter
from ..services.smart_cropper import SmartCropper
from ..services.table_extractor import TableExtractor
from ..services.formula_extractor import FormulaExtractor
from ..core.logging import get_logger

logger = get_logger("scene_builder")

TYPE_MAP = {
    "text": ElementType.TEXT,
    "image": ElementType.IMAGE,
    "table": ElementType.TABLE,
    "formula": ElementType.FORMULA,
    "diagram": ElementType.DIAGRAM,
    "shape": ElementType.SHAPE,
    "handwriting": ElementType.HANDWRITING,
    "stamp": ElementType.STAMP,
}


class SceneBuilder:
    """Builds structured scene graphs from PDF pages."""

    def __init__(self):
        self.project_store = get_project_store()
        self.file_store = get_file_store()
        self.rasterizer = PageRasterizer()
        self.ocr_router = OCRRouter()
        self.cropper = SmartCropper()
        self.table_extractor = TableExtractor()
        self.formula_extractor = FormulaExtractor()

    async def process_document(self, document_id: str,
                                progress_callback=None) -> DocumentSceneGraph:
        """Process an entire document: rasterize + analyze all pages."""
        scene = self.project_store.load_scene_graph(document_id)
        if not scene:
            raise ValueError(f"Document {document_id} not found")

        # Step 1: Rasterize all pages
        if progress_callback:
            await progress_callback(document_id, "rasterizing", 5, 0, scene.total_pages)

        await self.rasterizer.rasterize_document(document_id)
        scene = self.project_store.load_scene_graph(document_id)

        # Step 2: Analyze each page
        for page_idx in range(scene.total_pages):
            try:
                if progress_callback:
                    progress = 10 + (page_idx / max(scene.total_pages, 1)) * 80
                    await progress_callback(document_id, "analyzing", progress, page_idx, scene.total_pages)

                await self.process_page(document_id, page_idx)
            except Exception as e:
                logger.error(f"Failed to process page {page_idx}: {e}")
                page = scene.get_page(page_idx)
                if page:
                    page.processing_status = "error"
                    page.error_message = str(e)

        # Final save
        scene = self.project_store.load_scene_graph(document_id)
        if progress_callback:
            await progress_callback(document_id, "done", 100, scene.total_pages, scene.total_pages)

        logger.info(f"Document {document_id} processing complete")
        return scene

    async def process_page(self, document_id: str, page_index: int) -> PageScene:
        """Process a single page: analyze and build elements."""
        scene = self.project_store.load_scene_graph(document_id)
        if not scene:
            raise ValueError(f"Document {document_id} not found")

        page = scene.get_page(page_index)
        if not page:
            raise ValueError(f"Page {page_index} not found")

        # Get page image
        image_bytes = self.rasterizer.get_page_image_bytes(document_id, page_index)
        if not image_bytes:
            # Try rasterizing this page
            await self.rasterizer.rasterize_single_page(document_id, page_index)
            scene = self.project_store.load_scene_graph(document_id)
            page = scene.get_page(page_index)
            image_bytes = self.rasterizer.get_page_image_bytes(document_id, page_index)
            if not image_bytes:
                raise ValueError(f"Could not get image for page {page_index}")

        # Build hints for the OCR router
        hints = {
            "has_digital_text": scene.metadata.get("has_digital_text", False),
            "pdf_path": scene.metadata.get("pdf_path"),
            "page_index": page_index,
        }

        # Run analysis
        page.processing_status = "analyzing"
        self.project_store.save_scene_graph(document_id, scene)

        vlm_result = await self.ocr_router.analyze_page(
            image_bytes, page.width, page.height, hints
        )

        # Build elements from VLM result
        elements = []
        for i, raw_elem in enumerate(vlm_result.elements):
            elem_type_str = raw_elem.get("type", "text")
            elem_type = TYPE_MAP.get(elem_type_str, ElementType.UNKNOWN)
            bbox_list = raw_elem.get("bbox", [0, 0, 100, 100])

            element = DocumentElement(
                id=f"elem_{uuid.uuid4().hex[:8]}",
                type=elem_type,
                bbox=BBox.from_list(bbox_list),
                z_index=i + 1,
                editable=True,
                confidence=float(raw_elem.get("confidence", 0.5)),
                text=raw_elem.get("text", ""),
                latex=raw_elem.get("latex"),
                style=StyleMetadata(**raw_elem.get("style", {})) if raw_elem.get("style") else StyleMetadata(),
            )

            # Save element crop
            try:
                crop_path = self.cropper.save_element_crop(
                    document_id, page_index, element.id,
                    image_bytes, bbox_list
                )
                element.source_crop = crop_path
            except Exception as e:
                logger.warning(f"Failed to save crop for {element.id}: {e}")

            # Enrich specific element types
            if elem_type == ElementType.TABLE and not raw_elem.get("table_data"):
                try:
                    crop_bytes = self.cropper.crop_element(image_bytes, bbox_list)
                    table_data = await self.table_extractor.extract(crop_bytes)
                    if table_data:
                        element.table_data = table_data
                except Exception as e:
                    logger.warning(f"Table enrichment failed: {e}")

            if elem_type == ElementType.FORMULA and not element.latex:
                try:
                    crop_bytes = self.cropper.crop_element(image_bytes, bbox_list)
                    latex = await self.formula_extractor.extract(crop_bytes)
                    if latex:
                        element.latex = latex
                except Exception as e:
                    logger.warning(f"Formula enrichment failed: {e}")

            elements.append(element)

        # Set page as base image layer (z_index 0) + detected elements on top
        page.elements = elements
        page.processed = True
        page.processing_status = "done"
        page.processing_progress = 100.0

        self.project_store.save_scene_graph(document_id, scene)
        logger.info(f"Page {page_index}: {len(elements)} elements built")
        return page
