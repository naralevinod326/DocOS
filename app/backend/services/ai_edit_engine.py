"""DocOS - AI Edit Engine

Handles natural-language editing commands on selected elements.
Routes commands to the appropriate provider.
"""

import time
from typing import Dict, Any, List, Optional
from ..providers import get_best_provider, get_fallback_provider
from ..models.scene_graph import DocumentElement, CorrectionRecord
from ..storage.project_store import get_project_store
from ..core.logging import get_logger

logger = get_logger("ai_edit_engine")


class AIEditEngine:
    """Processes AI editing commands on document elements."""

    def __init__(self):
        self.project_store = get_project_store()

    async def execute_command(self, document_id: str, page_index: int,
                              element_ids: List[str], command: str,
                              context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute an AI command on selected elements."""
        scene = self.project_store.load_scene_graph(document_id)
        if not scene:
            return {"success": False, "message": "Document not found"}

        page = scene.get_page(page_index)
        if not page:
            return {"success": False, "message": "Page not found"}

        updated_elements = []
        provider = get_best_provider()
        command_lower = command.lower().strip()

        for elem_id in element_ids:
            element = None
            for e in page.elements:
                if e.id == elem_id:
                    element = e
                    break

            if not element:
                continue

            try:
                result = await self._apply_command(element, command, command_lower, provider, context)
                if result["success"]:
                    updated_elements.append({
                        "id": element.id,
                        "changes": result.get("changes", {}),
                    })
            except Exception as e:
                logger.error(f"Failed to execute command on {elem_id}: {e}")

        # Save updated scene
        self.project_store.save_scene_graph(document_id, scene)

        return {
            "success": len(updated_elements) > 0,
            "message": f"Updated {len(updated_elements)} element(s)",
            "updated_elements": updated_elements,
            "action_type": self._classify_command(command_lower),
        }

    async def _apply_command(self, element: DocumentElement, command: str,
                             command_lower: str, provider, context) -> Dict[str, Any]:
        """Apply a single command to an element."""
        # Delete/remove commands
        if any(w in command_lower for w in ["remove", "delete"]):
            element.visible = False
            return {"success": True, "changes": {"visible": False}}

        # Hide commands
        if "hide" in command_lower:
            element.visible = False
            return {"success": True, "changes": {"visible": False}}

        # Show commands
        if "show" in command_lower or "unhide" in command_lower:
            element.visible = True
            return {"success": True, "changes": {"visible": True}}

        # Lock/unlock
        if "lock" in command_lower:
            element.locked = True
            return {"success": True, "changes": {"locked": True}}
        if "unlock" in command_lower:
            element.locked = False
            return {"success": True, "changes": {"locked": False}}

        # Text editing commands - delegate to AI
        if element.text or element.type.value == "text":
            original = element.display_text
            edit_result = await provider.edit_text(original, command, context)

            if edit_result.success:
                old_text = element.text
                element.corrected_text = edit_result.edited_text
                element.confidence = 1.0  # User-approved via AI
                element.correction_history.append(CorrectionRecord(
                    timestamp=time.time(),
                    original_text=old_text,
                    corrected_text=edit_result.edited_text,
                    model_used=edit_result.provider_name,
                    confidence_before=element.confidence,
                    confidence_after=1.0,
                ))
                return {
                    "success": True,
                    "changes": {
                        "corrected_text": edit_result.edited_text,
                        "confidence": 1.0,
                    }
                }

        return {"success": False, "message": "Could not apply command"}

    def _classify_command(self, command_lower: str) -> str:
        """Classify the type of command."""
        if any(w in command_lower for w in ["remove", "delete"]):
            return "remove"
        if any(w in command_lower for w in ["replace", "change"]):
            return "replace"
        if any(w in command_lower for w in ["translate"]):
            return "translate"
        if any(w in command_lower for w in ["simplify", "simpler"]):
            return "simplify"
        if any(w in command_lower for w in ["fix", "correct", "ocr"]):
            return "fix_ocr"
        if any(w in command_lower for w in ["crop", "extract", "isolate"]):
            return "crop"
        if any(w in command_lower for w in ["hide"]):
            return "hide"
        return "edit"
