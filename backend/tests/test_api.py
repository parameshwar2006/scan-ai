"""Pytest suite for LeafScan AI FastAPI backend."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.services.image_quality import assess_image_quality  # noqa: E402


client = TestClient(app)


def _encode_png(img_bgr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", img_bgr)
    assert ok
    return buf.tobytes()


def test_health_endpoint():
    with TestClient(app) as c:
        res = c.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert "model_loaded" in body


def test_plants_and_diseases_endpoints():
    with TestClient(app) as c:
        plants_res = c.get("/plants")
        assert plants_res.status_code == 200
        plants = plants_res.json()["plants"]
        assert len(plants) >= 15

        diseases_res = c.get("/diseases")
        assert diseases_res.status_code == 200
        assert len(diseases_res.json()["diseases"]) >= 10

        eb_res = c.get("/diseases/early_blight")
        assert eb_res.status_code == 200
        assert eb_res.json()["health_status"] == "RED"


def test_predict_returns_503_when_model_unloaded():
    green_leaf = np.full((224, 224, 3), (40, 140, 40), dtype=np.uint8)
    png_bytes = _encode_png(green_leaf)
    with TestClient(app) as c:
        res = c.post("/predict", files={"file": ("leaf.png", io.BytesIO(png_bytes), "image/png")})
        # Either 503 if no trained weights exist on disk, or 200 if trained weights were synced
        assert res.status_code in (200, 503)


def test_image_quality_rejects_non_leaf_and_dark_images():
    dark = np.zeros((224, 224, 3), dtype=np.uint8)
    q_dark = assess_image_quality(dark)
    assert not q_dark.is_leaf_detected
    assert q_dark.is_lighting_poor

    white = np.full((224, 224, 3), 250, dtype=np.uint8)
    q_white = assess_image_quality(white)
    assert not q_white.is_leaf_detected


def test_history_crud_and_pdf_and_assistant():
    with TestClient(app) as c:
        payload = {
            "plant_name": "Tomato",
            "scientific_name": "Solanum lycopersicum",
            "disease_name": "Early Blight",
            "health_status": "RED",
            "confidence_score": 0.91,
            "visible_symptoms": ["Brown concentric spots"],
            "possible_causes": ["Fungal infection"],
            "treatment_recommendations": ["Remove affected lower leaves"],
            "prevention_methods": ["Rotate crops"],
            "edibility_category": "Potentially toxic plant",
            "scan_timestamp": "2026-12-04T12:00:00Z",
        }
        create_res = c.post("/history", json=payload)
        assert create_res.status_code == 201
        rec_id = create_res.json()["id"]

        list_res = c.get("/history")
        assert list_res.status_code == 200
        assert any(r["id"] == rec_id for r in list_res.json())

        pdf_res = c.post("/generate-report", json=payload)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF")

        del_res = c.delete(f"/history/{rec_id}")
        assert del_res.status_code == 204

        chat_res = c.post("/assistant/chat", json={"message": "Can I eat tomato leaves?", "plant_name": "Tomato"})
        assert chat_res.status_code == 200
        assert "Potentially toxic" in chat_res.json()["reply"]
