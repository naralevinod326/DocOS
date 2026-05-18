"""DocOS - Training Data Logger

Logs OCR corrections and user edits as JSONL for future model tuning.
"""

import json
import csv
import io
import time
from typing import Dict, Any, Optional, List
from ..storage.file_store import get_file_store
from ..core.logging import get_logger

logger = get_logger("training_data_logger")


class TrainingDataLogger:
    """Logs correction data for model training."""

    def __init__(self):
        self.file_store = get_file_store()

    def log_correction(self, document_id: str, page_index: int, element_id: str,
                       original_text: str, corrected_text: str,
                       model_used: str = "", confidence: float = 0.0,
                       element_type: str = "text", source_crop: str = "",
                       metadata: Optional[Dict[str, Any]] = None):
        """Log a single correction record."""
        record = {
            "timestamp": time.time(),
            "document_id": document_id,
            "page_index": page_index,
            "element_id": element_id,
            "element_type": element_type,
            "original_text": original_text,
            "corrected_text": corrected_text,
            "model_used": model_used,
            "confidence": confidence,
            "source_crop": source_crop,
            "metadata": metadata or {},
        }
        self.file_store.save_training_record(record)
        logger.info(f"Logged correction for {element_id} in doc {document_id}")

    def export_jsonl(self, document_id: Optional[str] = None) -> str:
        """Export correction data as JSONL string."""
        path = self.file_store.settings.training_data_path / "corrections.jsonl"
        if not path.exists():
            return ""

        lines = path.read_text(encoding="utf-8").strip().split("\n")
        if document_id:
            filtered = []
            for line in lines:
                try:
                    record = json.loads(line)
                    if record.get("document_id") == document_id:
                        filtered.append(line)
                except:
                    pass
            return "\n".join(filtered)
        return "\n".join(lines)

    def export_csv(self, document_id: Optional[str] = None) -> str:
        """Export correction data as CSV string."""
        jsonl = self.export_jsonl(document_id)
        if not jsonl:
            return ""

        records = [json.loads(line) for line in jsonl.strip().split("\n") if line.strip()]
        if not records:
            return ""

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            "timestamp", "document_id", "page_index", "element_id",
            "element_type", "original_text", "corrected_text",
            "model_used", "confidence", "source_crop"
        ])
        writer.writeheader()
        for r in records:
            row = {k: r.get(k, "") for k in writer.fieldnames}
            writer.writerow(row)
        return output.getvalue()

    def export_to_file(self, document_id: Optional[str] = None,
                       format: str = "jsonl") -> str:
        """Export and save to file."""
        if format == "csv":
            data = self.export_csv(document_id)
            ext = "csv"
        else:
            data = self.export_jsonl(document_id)
            ext = "jsonl"

        filename = f"corrections_{document_id or 'all'}.{ext}"
        path = self.file_store.save_export(
            document_id or "_training",
            filename,
            data.encode("utf-8")
        )
        return str(path)
