"""DocOS - API Request/Response Models"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    total_pages: int
    status: str = "uploaded"
    message: str = ""


class ProcessingStatus(BaseModel):
    document_id: str
    status: str  # uploading, rasterizing, detecting, extracting, done, error
    progress: float = 0.0  # 0-100
    current_page: int = 0
    total_pages: int = 0
    message: str = ""


class ElementUpdateRequest(BaseModel):
    text: Optional[str] = None
    corrected_text: Optional[str] = None
    bbox: Optional[List[float]] = None
    z_index: Optional[int] = None
    visible: Optional[bool] = None
    locked: Optional[bool] = None
    style: Optional[Dict[str, Any]] = None


class AiActionRequest(BaseModel):
    document_id: str
    page_index: int
    element_ids: List[str]
    command: str  # Natural language command
    context: Optional[Dict[str, Any]] = None


class AiActionResponse(BaseModel):
    success: bool
    message: str = ""
    updated_elements: List[Dict[str, Any]] = []
    action_type: str = ""


class ExportRequest(BaseModel):
    document_id: str
    format: str  # html, docx, pdf, json, training_data
    pages: Optional[List[int]] = None  # None = all pages
    options: Dict[str, Any] = {}


class ExportResponse(BaseModel):
    success: bool
    download_url: str = ""
    filename: str = ""
    format: str = ""
    message: str = ""


class OcrCorrectionRequest(BaseModel):
    document_id: str
    page_index: int
    element_id: str
    original_text: str
    corrected_text: str
    model_used: str = ""


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    demo_mode: bool = True
    gemini_available: bool = False
    storage_root: str = ""
