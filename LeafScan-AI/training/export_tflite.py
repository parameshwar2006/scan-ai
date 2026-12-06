"""Export trained Keras/SavedModel to optimized TensorFlow Lite and verify output parity."""

from __future__ import annotations

import argparse
import logging
import shutil
from pathlib import Path

import numpy as np
import tensorflow as tf
import yaml

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.export")


def export_tflite(cfg: dict, sync_app: bool = False) -> None:
    keras_path = Path(cfg["export"]["keras_path"])
    tflite_path = Path(cfg["export"]["tflite_path"])
    models_dir = Path(cfg["export"]["models_dir"])
    quant = cfg["export"].get("quantization", "fp16")

    if not keras_path.exists():
        raise FileNotFoundError(f"Trained Keras model not found at {keras_path}. Run training/train.py first.")

    model = tf.keras.models.load_model(keras_path)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    if quant == "fp16":
        converter.target_spec.supported_types = [tf.float16]

    tflite_bytes = converter.convert()
    tflite_path.parent.mkdir(parents=True, exist_ok=True)
    tflite_path.write_bytes(tflite_bytes)
    logger.info("Exported TFLite model (%.2f MB) -> %s", len(tflite_bytes) / (1024 * 1024), tflite_path)

    # Verify TFLite output parity against original Keras model
    interp = tf.lite.Interpreter(model_path=str(tflite_path))
    interp.allocate_tensors()
    in_det = interp.get_input_details()[0]
    out_det = interp.get_output_details()[0]

    rng = np.random.default_rng(42)
    sample = rng.uniform(0.0, 255.0, size=(1, 224, 224, 3)).astype(np.float32)
    keras_probs = model.predict(sample, verbose=0)
    interp.set_tensor(in_det["index"], sample)
    interp.invoke()
    tflite_probs = interp.get_tensor(out_det["index"])
    max_diff = float(np.max(np.abs(keras_probs - tflite_probs)))
    logger.info("Parity check (Keras vs TFLite max probability diff): %.6f", max_diff)

    if sync_app:
        root = Path(__file__).resolve().parents[2]
        for dest_dir in (root / "backend" / "models", root / "mobile" / "assets" / "ml"):
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tflite_path, dest_dir / "leafscan_model.tflite")
            for extra in ("labels.json", "calibration.json"):
                src = models_dir / extra
                if src.exists():
                    shutil.copy2(src, dest_dir / extra)
            if dest_dir.name == "models":
                shutil.copy2(keras_path, dest_dir / "best_model.keras")
        logger.info("Synced exported models into backend/models and mobile/assets/ml.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export trained model to TFLite and optionally sync to LeafScan AI.")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--sync", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    export_tflite(cfg, sync_app=args.sync)


if __name__ == "__main__":
    main()
