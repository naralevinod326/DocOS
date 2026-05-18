"""DocOS - Scene Graph Data Models

The scene graph is the core data structure. Every PDF page becomes a visual scene
with typed, positioned, editable elements.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
import uuid
import time


class ElementType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    TABLE = "table"
    FORMULA = "formula"
    DIAGRAM = "diagram"
    SHAPE = "shape"
    HANDWRITING = "handwriting"
    STAMP = "stamp"
    UNKNOWN = "unknown"


class BBox(BaseModel):
    """Bounding box: [x1, y1, x2, y2] in pixels from top-left."""
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    @property
    def center(self) -> tuple:
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)

    def to_list(self) -> List[float]:
        return [self.x1, self.y1, self.x2, self.y2]

    @classmethod
    def from_list(cls, coords: List[float]) -> "BBox":
        return cls(x1=coords[0], y1=coords[1], x2=coords[2], y2=coords[3])


class StyleMetadata(BaseModel):
    """Visual style information for an element."""
    font_family: Optional[str] = None
    font_size: Optional[float] = None
    font_weight: Optional[str] = None
    font_style: Optional[str] = None
    color: Optional[str] = None
    background_color: Optional[str] = None
    text_align: Optional[str] = None
    line_height: Optional[float] = None
    opacity: float = 1.0
    rotation: float = 0.0


class CorrectionRecord(BaseModel):
    """Record of a user correction for training data."""
    timestamp: float = Field(default_factory=time.time)
    original_text: str = ""
    corrected_text: str = ""
    model_used: str = ""
    confidence_before: float = 0.0
    confidence_after: float = 1.0
    user_id: str = "default"


class DocumentElement(BaseModel):
    """A single element in the page scene graph."""
    id: str = Field(default_factory=lambda: f"elem_{uuid.uuid4().hex[:8]}")
    type: ElementType = ElementType.TEXT
    bbox: BBox
    z_index: int = 0
    editable: bool = True
    visible: bool = True
    locked: bool = False
    confidence: float = 0.0
    text: str = ""
    corrected_text: Optional[str] = None
    latex: Optional[str] = None
    style: StyleMetadata = Field(default_factory=StyleMetadata)
    source_crop: Optional[str] = None  # Path to cropped image
    source_crop_base64: Optional[str] = None  # Base64 for inline
    table_data: Optional[List[List[str]]] = None  # For table elements
    metadata: Dict[str, Any] = Field(default_factory=dict)
    correction_history: List[CorrectionRecord] = Field(default_factory=list)

    @property
    def display_text(self) -> str:
        """Return corrected text if available, else raw OCR text."""
        return self.corrected_text if self.corrected_text else self.text


class PageScene(BaseModel):
    """Scene graph for a single PDF page."""
    page_index: int
    width: int
    height: int
    source_image: str = ""  # Path to rasterized page image
    source_image_url: Optional[str] = None  # URL for frontend
    elements: List[DocumentElement] = Field(default_factory=list)
    processed: bool = False
    processing_status: str = "pending"  # pending, processing, done, error
    processing_progress: float = 0.0
    error_message: Optional[str] = None


class DocumentSceneGraph(BaseModel):
    """Complete scene graph for a document."""
    document_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    filename: str = ""
    total_pages: int = 0
    pages: List[PageScene] = Field(default_factory=list)
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def get_page(self, index: int) -> Optional[PageScene]:
        for page in self.pages:
            if page.page_index == index:
                return page
        return None

    def get_element(self, page_index: int, element_id: str) -> Optional[DocumentElement]:
        page = self.get_page(page_index)
        if page:
            for elem in page.elements:
                if elem.id == element_id:
                    return elem
        return None
