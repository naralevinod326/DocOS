"""DocOS - AI Actions API Routes"""

from fastapi import APIRouter, HTTPException
from ..models.document_element import AiActionRequest, AiActionResponse
from ..services.ai_edit_engine import AIEditEngine
from ..core.logging import get_logger

logger = get_logger("api.ai_actions")
router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/action", response_model=AiActionResponse)
async def execute_ai_action(req: AiActionRequest):
    """Execute an AI command on selected elements."""
    engine = AIEditEngine()
    result = await engine.execute_command(
        document_id=req.document_id,
        page_index=req.page_index,
        element_ids=req.element_ids,
        command=req.command,
        context=req.context,
    )
    return AiActionResponse(
        success=result["success"],
        message=result.get("message", ""),
        updated_elements=result.get("updated_elements", []),
        action_type=result.get("action_type", "edit"),
    )
