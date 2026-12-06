"""Independent test-set evaluation: confusion matrix, per-class metrics, and inference speed."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
import yaml
from sklearn.metrics import classification_report, confusion_matrix


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate trained LeafScan AI model on independent test set.")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    splits_dir = Path(cfg["data"]["splits_dir"])
    eval_dir = Path(cfg["evaluation"]["output_dir"])
    eval_dir.mkdir(parents=True, exist_ok=True)
    img_size = tuple(cfg["data"]["img_size"])

    model = tf.keras.models.load_model(cfg["export"]["keras_path"])
    test_ds = tf.keras.utils.image_dataset_from_directory(
        splits_dir / "test", image_size=img_size, batch_size=cfg["training"]["batch_size"], label_mode="int", shuffle=False
    )
    class_names = test_ds.class_names
    y_true = np.concatenate([y.numpy() for _, y in test_ds], axis=0)

    t0 = time.perf_counter()
    probs = model.predict(test_ds, verbose=0)
    avg_ms = ((time.perf_counter() - t0) * 1000.0) / max(1, len(y_true))
    y_pred = np.argmax(probs, axis=1)

    report_txt = classification_report(y_true, y_pred, target_names=class_names, digits=4, zero_division=0)
    report_dict = classification_report(y_true, y_pred, target_names=class_names, output_dict=True, zero_division=0)

    full_txt = (
        f"Overall Test Accuracy: {report_dict['accuracy']:.4f}\n"
        f"Macro F1-Score: {report_dict['macro avg']['f1-score']:.4f}\n"
        f"Average Inference Time: {avg_ms:.2f} ms/image\n\n"
        + report_txt
    )
    (eval_dir / "classification_report.txt").write_text(full_txt, encoding="utf-8")
    (eval_dir / "test_metrics.json").write_text(
        json.dumps({"accuracy": report_dict["accuracy"], "macro_f1": report_dict["macro avg"]["f1-score"], "inference_ms": avg_ms}, indent=2),
        encoding="utf-8",
    )

    cm = confusion_matrix(y_true, y_pred)
    fig_size = max(8, min(26, int(len(class_names) * 0.6)))
    plt.figure(figsize=(fig_size, fig_size))
    sns.heatmap(cm, annot=len(class_names) <= 20, fmt="d", cmap="Greens", xticklabels=class_names, yticklabels=class_names)
    plt.title("LeafScan AI – Independent Test Confusion Matrix")
    plt.ylabel("True Label")
    plt.xlabel("Predicted Label")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    plt.savefig(eval_dir / "confusion_matrix.png", dpi=150)
    plt.close()
    print(full_txt)


if __name__ == "__main__":
    main()
