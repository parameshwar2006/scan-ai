"""Application settings loaded from environment variables."""

from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "LeafScan AI API"
    APP_ENV: str = "development"
    DEBUG: bool = False
    ALLOWED_ORIGINS: str = "*"

    KERAS_MODEL_PATH: str = "models/best_model.keras"
    TFLITE_MODEL_PATH: str = "models/leafscan_model.tflite"
    LABELS_PATH: str = "models/labels.json"
    CALIBRATION_PATH: str = "models/calibration.json"

    CONFIDENCE_THRESHOLD: float = 0.65
    POSSIBLE_DISEASE_THRESHOLD: float = 0.80
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024

    MIN_BLUR_LAPLACIAN_VAR: float = 45.0
    MIN_BRIGHTNESS: float = 35.0
    MAX_BRIGHTNESS: float = 235.0
    MIN_LEAF_AREA_RATIO: float = 0.08

    FIREBASE_CREDENTIALS_PATH: str = ""
    FIREBASE_STORAGE_BUCKET: str = ""
    SQLITE_DB_PATH: str = "data/leafscan.db"

    @property
    def cors_origins(self) -> List[str]:
        if self.ALLOWED_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    def resolve_path(self, rel_or_abs: str) -> Path:
        p = Path(rel_or_abs)
        if p.is_absolute():
            return p
        return Path(__file__).resolve().parents[2] / p


settings = Settings()
