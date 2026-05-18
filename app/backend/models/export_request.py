"""DocOS - Export Request Models"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel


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
    size_bytes: int = 0
    message: str = ""
