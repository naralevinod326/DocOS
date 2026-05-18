"""DocOS - Document API Routes

Handles document upload, processing, page retrieval, and element operations.
"""

import json
import base64
import asyncio
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Dict, Any

from ..services.pdf_ingest import PDFIngestor
from ..services.scene_builder import SceneBuilder
from ..storage.project_store import get_project_store
from ..storage.file_store import get_file_store
from ..models.document_element import ElementUpdateRequest, OcrCorrectionRequest
from ..services.training_data_logger import TrainingDataLogger
from ..core.config import get_settings
from ..core.logging import get_logger

logger = get_logger("api.documents")
router = APIRouter(prefix="/api/documents", tags=["documents"])

# Track processing status
_processing_status: Dict[str, Dict[str, Any]] = {}


async def _update_progress(doc_id: str, status: str, progress: float,
                           current_page: int, total_pages: int):
    """Update processing status (called by scene builder)."""
    _processing_status[doc_id] = {
        "status": status,
        "progress": progress,
        "current_page": current_page,
        "total_pages": total_pages,
    }


async def _process_document_bg(doc_id: str):
    """Background task to process a document."""
    try:
        builder = SceneBuilder()
        await builder.process_document(doc_id, progress_callback=_update_progress)
    except Exception as e:
        logger.error(f"Background processing failed for {doc_id}: {e}")
        _processing_status[doc_id] = {
            "status": "error",
            "progress": 0,
            "current_page": 0,
            "total_pages": 0,
            "error": str(e),
        }


@router.post("/upload")
async def upload_document(background_tasks: BackgroundTasks,
                          file: UploadFile = File(...)):
    """Upload a PDF and start processing."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    settings = get_settings()
    content = await file.read()

    if len(content) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(400, f"File too large. Max {settings.max_file_size_mb}MB")

    ingestor = PDFIngestor()
    result = await ingestor.ingest(file.filename, content)

    if not result["success"]:
        raise HTTPException(400, result.get("error", "Upload failed"))

    doc_id = result["document_id"]
    _processing_status[doc_id] = {
        "status": "queued",
        "progress": 0,
        "current_page": 0,
        "total_pages": result["total_pages"],
    }

    # Start processing in background
    background_tasks.add_task(_process_document_bg, doc_id)

    return result


@router.get("/list")
async def list_documents():
    """List all documents."""
    store = get_project_store()
    return store.list_projects()


@router.get("/{document_id}")
async def get_document(document_id: str):
    """Get document scene graph."""
    store = get_project_store()
    scene = store.load_scene_graph(document_id)
    if not scene:
        raise HTTPException(404, "Document not found")
    return json.loads(scene.model_dump_json())


@router.get("/{document_id}/status")
async def get_processing_status(document_id: str):
    """Get document processing status."""
    if document_id in _processing_status:
        return _processing_status[document_id]
    store = get_project_store()
    scene = store.load_scene_graph(document_id)
    if not scene:
        raise HTTPException(404, "Document not found")
    all_done = all(p.processing_status == "done" for p in scene.pages)
    return {
        "status": "done" if all_done else "processing",
        "progress": 100 if all_done else 50,
        "current_page": scene.total_pages if all_done else 0,
        "total_pages": scene.total_pages,
    }


@router.get("/{document_id}/page/{page_index}/image")
async def get_page_image(document_id: str, page_index: int):
    """Get page image as base64."""
    file_store = get_file_store()
    b64 = file_store.get_page_image_base64(document_id, page_index)
    if not b64:
        raise HTTPException(404, "Page image not found")
    return {"image": b64, "page_index": page_index}


@router.put("/{document_id}/page/{page_index}/element/{element_id}")
async def update_element(document_id: str, page_index: int, element_id: str,
                         update: ElementUpdateRequest):
    """Update a single element."""
    store = get_project_store()
    updates = update.model_dump(exclude_none=True)

    if "bbox" in updates and updates["bbox"]:
        from ..models.scene_graph import BBox
        updates["bbox"] = BBox.from_list(updates["bbox"])

    if "style" in updates and updates["style"]:
        from ..models.scene_graph import StyleMetadata
        updates["style"] = StyleMetadata(**updates["style"])

    success = store.update_element(document_id, page_index, element_id, updates)
    if not success:
        raise HTTPException(404, "Element not found")
    return {"success": True}


@router.delete("/{document_id}/page/{page_index}/element/{element_id}")
async def delete_element(document_id: str, page_index: int, element_id: str):
    """Delete an element."""
    store = get_project_store()
    success = store.delete_element(document_id, page_index, element_id)
    if not success:
        raise HTTPException(404, "Element not found")
    return {"success": True}


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and all its data."""
    store = get_project_store()
    success = store.delete_project(document_id)
    if not success:
        raise HTTPException(404, "Document not found")
    return {"success": True}


@router.post("/{document_id}/page/{page_index}/element/{element_id}/correct")
async def correct_ocr(document_id: str, page_index: int, element_id: str,
                      req: OcrCorrectionRequest):
    """Save an OCR correction."""
    store = get_project_store()
    scene = store.load_scene_graph(document_id)
    if not scene:
        raise HTTPException(404, "Document not found")

    element = scene.get_element(page_index, element_id)
    if not element:
        raise HTTPException(404, "Element not found")

    # Update element
    from ..models.scene_graph import CorrectionRecord
    import time
    element.corrected_text = req.corrected_text
    element.confidence = 1.0
    element.correction_history.append(CorrectionRecord(
        timestamp=time.time(),
        original_text=req.original_text,
        corrected_text=req.corrected_text,
        model_used=req.model_used,
    ))
    store.save_scene_graph(document_id, scene)

    # Log for training data
    tlogger = TrainingDataLogger()
    tlogger.log_correction(
        document_id=document_id,
        page_index=page_index,
        element_id=element_id,
        original_text=req.original_text,
        corrected_text=req.corrected_text,
        model_used=req.model_used,
        confidence=element.confidence,
        element_type=element.type.value,
        source_crop=element.source_crop or "",
    )

    return {"success": True}


@router.post("/{document_id}/reprocess/{page_index}")
async def reprocess_page(document_id: str, page_index: int,
                         background_tasks: BackgroundTasks):
    """Re-process a single page."""
    async def _reprocess():
        try:
            builder = SceneBuilder()
            await builder.process_page(document_id, page_index)
        except Exception as e:
            logger.error(f"Reprocess failed for {document_id} page {page_index}: {e}")

    background_tasks.add_task(_reprocess)
    return {"success": True, "message": f"Reprocessing page {page_index}"}
