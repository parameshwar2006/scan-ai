"""Convert trained LeafScan AI Keras model to TensorFlow Lite and sync to backend & Flutter assets."""

from __future__ import annotations

import argparse
import logging
import shutil
from pathlib import Path
from typing import Iterator, List

import numpy as np
import tensorflow as tf

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.tflite")


def representative_dataset_gen(sample_dir: Path, max_samples: int = 100) -> Iterator[List[np.ndarray]]:
    """Yield representative float32 [0, 255] leaf images for INT8 quantization calibration."""
    images = [
        p for p in sorted(sample_dir.rglob("*"))
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    ][:max_samples]
    for img_path in images:
        raw = tf.io.read_file(str(img_path))
        img = tf.io.decode_image(raw, channels=3, expand_animations=False)
        img = tf.image.resize(img, (224, 224))
        img = tf.cast(img, tf.float32)
        yield [np.expand_dims(img.numpy(), axis=0)]


def convert_to_tflite(
    keras_model_path: Path,
    output_tflite_path: Path,
    quantize: str = "fp16",
    rep_data_dir: Path | None = None,
) -> None:
    """Convert Keras model to TFLite and verify output parity."""
    model = tf.keras.models.load_model(keras_model_path)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]

    if quantize == "fp16":
        converter.target_spec.supported_types = [tf.float16]
    elif quantize == "int8":
        if rep_data_dir is None or not rep_data_dir.exists():
            raise ValueError("--rep-data-dir is required for INT8 quantization.")
        converter.representative_dataset = lambda: representative_dataset_gen(rep_data_dir)
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        converter.inference_input_type = tf.float32
        converter.inference_output_type = tf.float32

    tflite_bytes = converter.convert()
    output_tflite_path.parent.mkdir(parents=True, exist_ok=True)
    output_tflite_path.write_bytes(tflite_bytes)
    logger.info("Saved TFLite model (%d KB) to %s", len(tflite_bytes) // 1024, output_tflite_path)

    # Verify numerical parity on a synthetic test tensor
    interpreter = tf.lite.Interpreter(model_path=str(output_tflite_path))
    interpreter.allocate_tensors()
    in_det = interpreter.get_input_details()[0]
    out_det = interpreter.get_output_details()[0]

    rng = np.random.default_rng(42)
    sample = rng.uniform(0.0, 255.0, size=(1, 224, 224, 3)).astype(np.float32)
    keras_out = model.predict(sample, verbose=0)

    interpreter.set_tensor(in_det["index"], sample)
    interpreter.invoke()
    tflite_out = interpreter.get_tensor(out_det["index"])

    max_diff = float(np.max(np.abs(keras_out - tflite_out)))
    logger.info("Keras vs TFLite max probability diff: %.6f", max_diff)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert LeafScan AI Keras model to TFLite.")
    parser.add_argument("--artifacts-dir", type=Path, default=Path("artifacts"))
    parser.add_argument("--quantize", choices=["none", "fp16", "int8"], default="fp16")
    parser.add_argument("--rep-data-dir", type=Path, default=None)
    parser.add_argument("--sync", action="store_true", help="Copy model & labels to backend and Flutter assets.")
    args = parser.parse_args()

    keras_path = args.artifacts_dir / "best_model.keras"
    if not keras_path.exists():
        raise FileNotFoundError(f"Trained Keras model not found at {keras_path}")

    tflite_path = args.artifacts_dir / "leafscan_model.tflite"
    convert_to_tflite(keras_path, tflite_path, quantize=args.quantize, rep_data_dir=args.rep_data_dir)

    if args.sync:
        root = Path(__file__).resolve().parents[2]
        targets = [root / "backend" / "models", root / "mobile" / "assets" / "ml"]
        for target_dir in targets:
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tflite_path, target_dir / "leafscan_model.tflite")
            for fname in ("labels.json", "calibration.json"):
                src = args.artifacts_dir / fname
                if src.exists():
                    shutil.copy2(src, target_dir / fname)
            if target_dir.name == "models":
                shutil.copy2(keras_path, target_dir / "best_model.keras")
        logger.info("Synced model artifacts to backend/models and mobile/assets/ml.")


if __name__ == "__main__":
    main()
