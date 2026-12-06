"""CLI inference script using inference/disease_detector.py."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from inference.disease_detector import LeafScanDetector  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run LeafScan AI inference on a leaf image.")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--model", type=Path, default=Path("models/leafscan_model.keras"))
    parser.add_argument("--labels", type=Path, default=Path("models/labels.json"))
    parser.add_argument("--calibration", type=Path, default=Path("models/calibration.json"))
    parser.add_argument("--threshold", type=float, default=0.65)
    parser.add_argument("--gradcam-out", type=Path, default=None)
    args = parser.parse_args()

    detector = LeafScanDetector(
        model_path=args.model,
        labels_path=args.labels,
        calibration_path=args.calibration,
        confidence_threshold=args.threshold,
    )
    result = detector.predict_file(args.image, gradcam_out=args.gradcam_out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
