"""DocOS - Export API Routes"""

import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from ..models.export_request import ExportRequest, ExportResponse
from ..storage.project_store import get_project_store
from ..services.export_html import HTMLExporter
from ..services.export_docx import DOCXExporter
from ..services.export_pdf import PDFExporter
from ..services.training_data_logger import TrainingDataLogger
from ..core.logging import get_logger

logger = get_logger("api.export")
router = APIRouter(prefix="/api/export", tags=["export"])


@router.post("/")
async def export_document(req: ExportRequest):
    """Export a document in the requested format."""
    store = get_project_store()
    scene = store.load_scene_graph(req.document_id)
    if not scene:
        raise HTTPException(404, "Document not found")

    try:
        if req.format == "html":
            exporter = HTMLExporter()
            html = exporter.export(scene, req.pages)
            return Response(
                content=html,
                media_type="text/html",
                headers={
                    "Content-Disposition": f'attachment; filename="{scene.filename.rsplit(".", 1)[0]}.html"'
                }
            )

        elif req.format == "docx":
            exporter = DOCXExporter()
            docx_bytes = exporter.export(scene, req.pages)
            return Response(
                content=docx_bytes,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={
                    "Content-Disposition": f'attachment; filename="{scene.filename.rsplit(".", 1)[0]}.docx"'
                }
            )

        elif req.format == "pdf":
            exporter = PDFExporter()
            pdf_bytes = exporter.export(scene, req.pages)
            return Response(
                content=pdf_bytes,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'attachment; filename="{scene.filename.rsplit(".", 1)[0]}_export.pdf"'
                }
            )

        elif req.format == "json":
            scene_json = scene.model_dump_json(indent=2)
            return Response(
                content=scene_json,
                media_type="application/json",
                headers={
                    "Content-Disposition": f'attachment; filename="{scene.filename.rsplit(".", 1)[0]}_scene.json"'
                }
            )

        elif req.format == "training_data":
            tlogger = TrainingDataLogger()
            fmt = req.options.get("training_format", "jsonl")
            data = tlogger.export_jsonl(req.document_id) if fmt == "jsonl" else tlogger.export_csv(req.document_id)
            ext = "jsonl" if fmt == "jsonl" else "csv"
            return Response(
                content=data,
                media_type="text/plain",
                headers={
                    "Content-Disposition": f'attachment; filename="corrections_{req.document_id}.{ext}"'
                }
            )

        else:
            raise HTTPException(400, f"Unsupported format: {req.format}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export failed: {e}")
        raise HTTPException(500, f"Export failed: {str(e)}")
