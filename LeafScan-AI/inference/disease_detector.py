"""Production LeafScan AI detector with confidence thresholding, UNKNOWN gating, and verified references."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

import cv2
import numpy as np
import tensorflow as tf

from inference.gradcam import GRADCAM_DISCLAIMER, compute_gradcam_overlay
from inference.image_preprocessing import check_leaf_quality, preprocess_for_inference


BOTANICAL_SCIENTIFIC_NAMES: Dict[str, str] = {
    "tomato": "Solanum lycopersicum",
    "potato": "Solanum tuberosum",
    "apple": "Malus domestica",
    "mango": "Mangifera indica",
    "banana": "Musa acuminata",
    "grape": "Vitis vinifera",
    "rice": "Oryza sativa",
    "wheat": "Triticum aestivum",
    "maize": "Zea mays",
    "corn": "Zea mays",
    "chilli": "Capsicum annuum",
    "pepper": "Capsicum annuum",
    "cotton": "Gossypium hirsutum",
    "lemon": "Citrus limon",
    "strawberry": "Fragaria × ananassa",
    "cucumber": "Cucumis sativus",
}


class LeafScanDetector:
    """Loads trained Keras or TFLite model and returns structured, calibrated predictions."""

    def __init__(
        self,
        model_path: Path,
        labels_path: Path,
        calibration_path: Optional[Path] = None,
        confidence_threshold: float = 0.65,
    ) -> None:
        if not model_path.exists():
            raise FileNotFoundError(f"Trained model not found at {model_path}. Run training/train.py first.")
        if not labels_path.exists():
            raise FileNotFoundError(f"Labels file not found at {labels_path}.")

        self.labels: Dict[int, str] = {
            int(k): str(v) for k, v in json.loads(labels_path.read_text(encoding="utf-8")).items()
        }
        self.temperature = 1.0
        if calibration_path and calibration_path.exists():
            self.temperature = float(json.loads(calibration_path.read_text(encoding="utf-8")).get("temperature", 1.0))

        self.confidence_threshold = confidence_threshold
        self.keras_model = None
        self.logits_model = None
        self.tflite_interp = None

        if model_path.suffix == ".tflite":
            self.tflite_interp = tf.lite.Interpreter(model_path=str(model_path))
            self.tflite_interp.allocate_tensors()
        else:
            self.keras_model = tf.keras.models.load_model(model_path)
            try:
                self.logits_model = tf.keras.Model(
                    inputs=self.keras_model.input,
                    outputs=self.keras_model.get_layer("logits").output,
                )
            except Exception:
                self.logits_model = None

    def _predict_probs(self, batch: np.ndarray) -> np.ndarray:
        if self.logits_model is not None:
            logits = self.logits_model.predict(batch, verbose=0)[0]
            scaled = logits / max(self.temperature, 1e-3)
            e = np.exp(scaled - np.max(scaled))
            return e / np.sum(e)
        if self.keras_model is not None:
            return self.keras_model.predict(batch, verbose=0)[0]
        in_det = self.tflite_interp.get_input_details()[0]
        out_det = self.tflite_interp.get_output_details()[0]
        self.tflite_interp.set_tensor(in_det["index"], batch)
        self.tflite_interp.invoke()
        return self.tflite_interp.get_tensor(out_det["index"])[0]

    def predict_file(self, image_path: Path, gradcam_out: Optional[Path] = None) -> Dict:
        img_bgr = cv2.imread(str(image_path))
        if img_bgr is None:
            raise ValueError(f"Could not read image: {image_path}")

        quality = check_leaf_quality(img_bgr)
        if not quality.is_valid_leaf:
            return {
                "plant_name": "UNKNOWN",
                "scientific_name": None,
                "disease_name": "UNKNOWN",
                "health_condition": "GREY – Unknown",
                "prediction_confidence": 0.0,
                "visible_symptoms": [quality.reason],
                "general_treatment_information": ["Capture a clear, well-lit close-up of a single plant leaf."],
                "prevention_recommendations": ["Ensure the leaf is in focus and fills the frame."],
                "model_limitations": "Rejected by image quality / non-leaf gate.",
            }

        batch, rgb_224 = preprocess_for_inference(img_bgr)
        probs = self._predict_probs(batch)
        top_idx = int(np.argmax(probs))
        confidence = float(probs[top_idx])

        if confidence < self.confidence_threshold or top_idx not in self.labels:
            return {
                "plant_name": "UNKNOWN",
                "scientific_name": None,
                "disease_name": "UNKNOWN",
                "health_condition": "GREY – Unknown",
                "prediction_confidence": round(confidence, 4),
                "visible_symptoms": [f"Low model confidence ({confidence:.1%} < {self.confidence_threshold:.0%})."],
                "general_treatment_information": ["Consult an agricultural expert or capture a clearer image."],
                "prevention_recommendations": ["Unsupported species or ambiguous symptoms cannot be reliably classified."],
                "model_limitations": "High softmax scores do not guarantee correctness; below-threshold outputs return UNKNOWN.",
            }

        raw_label = self.labels[top_idx]
        plant_raw, disease_raw = raw_label.split("___", 1) if "___" in raw_label else (raw_label, "Unknown")
        plant_key = plant_raw.lower().split("_")[0]
        plant_name = plant_raw.replace("_", " ").title()
        disease_name = disease_raw.replace("_", " ").title()
        is_healthy = "healthy" in disease_raw.lower()

        if gradcam_out and self.keras_model is not None:
            overlay_rgb = compute_gradcam_overlay(self.keras_model, batch, rgb_224, top_idx)
            gradcam_out.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(gradcam_out), cv2.cvtColor(overlay_rgb, cv2.COLOR_RGB2BGR))

        return {
            "plant_name": plant_name,
            "scientific_name": BOTANICAL_SCIENTIFIC_NAMES.get(plant_key),
            "disease_name": disease_name,
            "health_condition": "GREEN – Healthy" if is_healthy else "RED – Unhealthy",
            "prediction_confidence": round(confidence, 4),
            "visible_symptoms": ["No disease lesions detected." if is_healthy else f"Visual pattern matches trained class '{disease_name}'."],
            "general_treatment_information": [
                "Maintain regular watering at root zone." if is_healthy else "Remove severely affected leaves and consult a local agricultural specialist."
            ],
            "prevention_recommendations": ["Maintain airflow, crop rotation, and clean tools."],
            "model_limitations": (
                f"Trained on supported dataset classes only; softmax confidence ({confidence:.1%}) is not a guarantee. "
                + GRADCAM_DISCLAIMER
            ),
        }
