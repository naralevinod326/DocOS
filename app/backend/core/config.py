"""DocOS Backend - Core Configuration"""

import os
import logging
from pathlib import Path
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Storage
    storage_root: str = Field(
        default="./storage",
        alias="DOCOS_STORAGE_ROOT"
    )

    # Gemini API Keys (rotated)
    gemini_api_key_1: str = Field(default="", alias="GEMINI_API_KEY_1")
    gemini_api_key_2: str = Field(default="", alias="GEMINI_API_KEY_2")
    gemini_api_key_3: str = Field(default="", alias="GEMINI_API_KEY_3")

    # URLs
    backend_url: str = Field(default="http://localhost:8000", alias="BACKEND_URL")
    frontend_url: str = Field(default="http://localhost:3000", alias="FRONTEND_URL")

    # Mode
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")

    # Provider selection
    ocr_provider: str = Field(default="auto", alias="OCR_PROVIDER")
    vlm_provider: str = Field(default="auto", alias="VLM_PROVIDER")

    # Processing
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    page_dpi: int = Field(default=200, alias="PAGE_DPI")
    max_file_size_mb: int = Field(default=50, alias="MAX_FILE_SIZE_MB")

    # ngrok
    ngrok_auth_token: str = Field(default="", alias="NGROK_AUTH_TOKEN")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        populate_by_name = True

    @property
    def gemini_keys(self) -> List[str]:
        """Return list of available Gemini API keys."""
        keys = [self.gemini_api_key_1, self.gemini_api_key_2, self.gemini_api_key_3]
        return [k for k in keys if k.strip()]

    @property
    def has_gemini(self) -> bool:
        return len(self.gemini_keys) > 0

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_root)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def uploads_path(self) -> Path:
        p = self.storage_path / "uploads"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def projects_path(self) -> Path:
        p = self.storage_path / "projects"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def exports_path(self) -> Path:
        p = self.storage_path / "exports"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def training_data_path(self) -> Path:
        p = self.storage_path / "training_data"
        p.mkdir(parents=True, exist_ok=True)
        return p


# Singleton
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
