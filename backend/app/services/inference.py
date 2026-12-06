"""Real TensorFlow / TFLite plant leaf inference service for LeafScan AI."""

from __future__ import annotations

import base64
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.core.config import settings
from app.schemas.prediction import EdibilityInfo, LeafPredictionResult, QualityMetrics
from app.services.image_quality import assess_image_quality, extract_leaf_crops
from app.services.knowledge_base import DISEASE_LIBRARY, SUPPORTED_PLANTS, parse_model_label

logger = logging.getLogger("leafscan.inference")


class ModelNotLoadedError(RuntimeError):
    """Raised when trained model weights are missing and real inference cannot run."""


class LeafInferenceService:
    """Manages Keras / TFLite model loading, calibrated inference, and Grad-CAM."""

    def __init__(self) -> None:
        self.keras_model = None
        self.logits_model = None
        self.tflite_interpreter = None
        self.labels: Dict[int, str] = {}
        self.temperature: float = 1.0
        self.model_version: str = "unloaded"

    @property
    def is_loaded(self) -> bool:
        return (self.keras_model is not None or self.tflite_interpreter is not None) and bool(self.labels)

    def load(self) -> None:
        """Load trained Keras/TFLite models and label map if available on disk."""
        labels_path = settings.resolve_path(settings.LABELS_PATH)
        cal_path = settings.resolve_path(settings.CALIBRATION_PATH)
        keras_path = settings.resolve_path(settings.KERAS_MODEL_PATH)
        tflite_path = settings.resolve_path(settings.TFLITE_MODEL_PATH)

        if not labels_path.exists():
            logger.warning("Labels file not found at %s. Inference unavailable until model is trained.", labels_path)
            return

        raw_labels = json.loads(labels_path.read_text(encoding="utf-8"))
        self.labels = {int(k): str(v) for k, v in raw_labels.items()}

        if cal_path.exists():
            cal_data = json.loads(cal_path.read_text(encoding="utf-8"))
            self.temperature = float(cal_data.get("temperature", 1.0))

        try:
            import tensorflow as tf

            if keras_path.exists():
                self.keras_model = tf.keras.models.load_model(keras_path)
                try:
                    logits_out = self.keras_model.get_layer("logits").output
                    self.logits_model = tf.keras.Model(inputs=self.keras_model.input, outputs=logits_out)
                except Exception:
                    self.logits_model = None
                self.model_version = f"keras:{keras_path.name}"
                logger.info("Loaded Keras model from %s (%d classes)", keras_path, len(self.labels))

            if tflite_path.exists():
                self.tflite_interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
                self.tflite_interpreter.allocate_tensors()
                if self.model_version == "unloaded":
                    self.model_version = f"tflite:{tflite_path.name}"
                logger.info("Loaded TFLite model from %s", tflite_path)
        except Exception as exc:
            logger.error("Failed to load TensorFlow model: %s", exc)

    def _preprocess(self, img_bgr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (224, 224), interpolation=cv2.INTER_LINEAR)
        batch = np.expand_dims(resized.astype(np.float32), axis=0)
        return batch, resized

    def _predict_probs(self, batch: np.ndarray) -> np.ndarray:
        if self.logits_model is not None:
            logits = self.logits_model.predict(batch, verbose=0)[0]
            scaled = logits / max(self.temperature, 1e-3)
            exp_s = np.exp(scaled - np.max(scaled))
            return exp_s / np.sum(exp_s)

        if self.keras_model is not None:
            return self.keras_model.predict(batch, verbose=0)[0]

        if self.tflite_interpreter is not None:
            in_det = self.tflite_interpreter.get_input_details()[0]
            out_det = self.tflite_interpreter.get_output_details()[0]
            self.tflite_interpreter.set_tensor(in_det["index"], batch)
            self.tflite_interpreter.invoke()
            return self.tflite_interpreter.get_tensor(out_det["index"])[0]

        raise ModelNotLoadedError(
            "No trained model is loaded. Train the MobileNetV3 model with ml/src/train.py "
            "and sync artifacts using ml/src/convert_tflite.py --sync."
        )

    def _generate_gradcam_b64(self, batch: np.ndarray, rgb_224: np.ndarray, class_idx: int) -> Optional[str]:
        if self.keras_model is None:
            return None
        try:
            import tensorflow as tf

            backbone = next(
                (l for l in self.keras_model.layers if isinstance(l, tf.keras.Model) and "mobilenet" in l.name.lower()),
                None,
            )
            if backbone is None:
                return None
            last_conv = next((l for l in reversed(backbone.layers) if len(l.output.shape) == 4), None)
            if last_conv is None:
                return None

            grad_model = tf.keras.Model(inputs=backbone.input, outputs=[last_conv.output, backbone.output])
            gap_layer = self.keras_model.get_layer("gap")
            bn_layer = self.keras_model.get_layer("head_bn")
            logits_layer = self.keras_model.get_layer("logits")

            with tf.GradientTape() as tape:
                conv_out, bb_out = grad_model(tf.cast(batch, tf.float32), training=False)
                tape.watch(conv_out)
                x = bn_layer(gap_layer(bb_out), training=False)
                logits = logits_layer(x)
                score = logits[:, class_idx]

            grads = tape.gradient(score, conv_out)
            if grads is None:
                return None
            weights = tf.reduce_mean(grads, axis=(0, 1, 2))
            heatmap = tf.nn.relu(tf.reduce_sum(conv_out[0] * weights, axis=-1))
            max_v = tf.reduce_max(heatmap)
            if max_v > 0:
                heatmap = heatmap / max_v
            hm_resized = cv2.resize(heatmap.numpy().astype(np.float32), (224, 224))
            hm_uint8 = np.uint8(255 * np.clip(hm_resized, 0.0, 1.0))
            jet_rgb = cv2.cvtColor(cv2.applyColorMap(hm_uint8, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
            overlay = cv2.addWeighted(rgb_224, 0.6, jet_rgb, 0.4, 0)
            ok, buf = cv2.imencode(".png", cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
            if not ok:
                return None
            return base64.b64encode(buf.tobytes()).decode("ascii")
        except Exception as exc:
            logger.debug("Grad-CAM generation skipped: %s", exc)
            return None

    def _unknown_result(
        self,
        leaf_index: int,
        quality: QualityMetrics,
        confidence: float,
        reason: str,
        timestamp: str,
    ) -> LeafPredictionResult:
        return LeafPredictionResult(
            leaf_index=leaf_index,
            plant_name="Unknown",
            scientific_name="Not identified",
            disease_name="Unknown / Insufficient Information",
            health_status="GREY",
            health_label="Unknown",
            confidence_score=round(confidence, 4),
            confidence_percentage=int(round(confidence * 100)),
            severity=None,
            severity_supported=False,
            prediction_type="unknown",
            visible_symptoms=[reason],
            possible_causes=["Unsupported plant species, poor image quality, or low model confidence."],
            treatment_recommendations=[
                "Capture a clear, well-lit, close-up photo of a single leaf against a neutral background."
            ],
            prevention_methods=["Ensure the plant species is among supported crops before relying on AI screening."],
            environmental_factors=["Image capture conditions prevented reliable assessment."],
            edibility_info=EdibilityInfo(
                category="Edibility unknown",
                visible_damage_detected=False,
                further_inspection_required=True,
                consumption_suitability="Cannot be confirmed — plant species could not be reliably identified.",
            ),
            model_limitations=(
                "Result classified as GREY (Unknown) because image quality or prediction confidence "
                "did not meet the validated threshold."
            ),
            gradcam_base64=None,
            quality_metrics=quality,
            scan_timestamp=timestamp,
        )

    def predict(
        self,
        img_bgr: np.ndarray,
        confidence_threshold: Optional[float] = None,
        multi_leaf: bool = False,
        include_gradcam: bool = True,
    ) -> Tuple[List[LeafPredictionResult], bool]:
        """Run quality checks, optional multi-leaf segmentation, and calibrated inference."""
        if not self.is_loaded:
            raise ModelNotLoadedError(
                "Trained AI model not found. Please train the model (ml/src/train.py) and "
                "place best_model.keras / leafscan_model.tflite + labels.json in backend/models/."
            )

        threshold = confidence_threshold if confidence_threshold is not None else settings.CONFIDENCE_THRESHOLD
        timestamp = datetime.now(timezone.utc).isoformat()

        crops = extract_leaf_crops(img_bgr) if multi_leaf else [(img_bgr, (0, 0, img_bgr.shape[1], img_bgr.shape[0]))]
        results: List[LeafPredictionResult] = []

        for idx, (crop_bgr, _) in enumerate(crops):
            quality = assess_image_quality(crop_bgr)
            if not quality.is_leaf_detected or quality.is_blurry or quality.is_lighting_poor:
                results.append(self._unknown_result(idx, quality, 0.0, quality.guidance_message, timestamp))
                continue

            batch, rgb_224 = self._preprocess(crop_bgr)
            probs = self._predict_probs(batch)
            top_idx = int(np.argmax(probs))
            confidence = float(probs[top_idx])

            if confidence < threshold or top_idx not in self.labels:
                results.append(
                    self._unknown_result(
                        idx,
                        quality,
                        confidence,
                        f"Model confidence ({confidence:.0%}) is below threshold ({threshold:.0%}).",
                        timestamp,
                    )
                )
                continue

            raw_label = self.labels[top_idx]
            plant_key, disease_key, display_disease = parse_model_label(raw_label)
            plant_info = SUPPORTED_PLANTS.get(plant_key)
            disease_info = DISEASE_LIBRARY.get(disease_key, DISEASE_LIBRARY["leaf_spot"])

            if disease_key == "healthy":
                health_status = "GREEN"
                health_label = "Healthy"
                prediction_type = "confirmed_model_class"
            elif disease_key in {"nutrient_deficiency", "pest_damage"} or confidence < settings.POSSIBLE_DISEASE_THRESHOLD:
                health_status = "ORANGE"
                health_label = "Possible Disease"
                prediction_type = "suspected_visual_symptom"
            else:
                health_status = "RED"
                health_label = "Unhealthy"
                prediction_type = "confirmed_model_class"

            edibility_cat = plant_info["edibility_category"] if plant_info else "Edibility unknown"
            visible_damage = disease_key != "healthy"
            suitability = (
                f"Cannot be confirmed from an image. {plant_info['edibility_notes']}"
                if plant_info
                else "Cannot be confirmed from an image."
            )

            gradcam_b64 = self._generate_gradcam_b64(batch, rgb_224, top_idx) if include_gradcam else None

            results.append(
                LeafPredictionResult(
                    leaf_index=idx,
                    plant_name=plant_info["plant_name"] if plant_info else plant_key.title(),
                    scientific_name=plant_info["scientific_name"] if plant_info else "Unknown species",
                    disease_name=disease_info["disease_name"] if disease_key in DISEASE_LIBRARY else display_disease,
                    health_status=health_status,
                    health_label=health_label,
                    confidence_score=round(confidence, 4),
                    confidence_percentage=int(round(confidence * 100)),
                    severity=None,
                    severity_supported=False,
                    prediction_type=prediction_type,
                    visible_symptoms=disease_info["visible_symptoms"],
                    possible_causes=disease_info["possible_causes"],
                    treatment_recommendations=disease_info["treatment_recommendations"],
                    prevention_methods=disease_info["prevention_methods"],
                    environmental_factors=disease_info["environmental_factors"],
                    edibility_info=EdibilityInfo(
                        category=edibility_cat,
                        visible_damage_detected=visible_damage,
                        further_inspection_required=True,
                        consumption_suitability=suitability,
                    ),
                    model_limitations=(
                        "AI visual screening only; trained on supported leaf classes. "
                        "Severity is omitted because no validated severity model is loaded. "
                        "Consult an agricultural expert for definitive diagnosis."
                    ),
                    gradcam_base64=gradcam_b64,
                    quality_metrics=quality,
                    scan_timestamp=timestamp,
                )
            )

        return results, len(results) > 1


inference_service = LeafInferenceService()
