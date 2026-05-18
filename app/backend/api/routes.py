"""DocOS - API Routes Aggregator"""

from fastapi import APIRouter
from .documents import router as documents_router
from .ai_actions import router as ai_router
from .export import router as export_router

api_router = APIRouter()
api_router.include_router(documents_router)
api_router.include_router(ai_router)
api_router.include_router(export_router)
