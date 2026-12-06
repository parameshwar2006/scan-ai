"""End-to-end training, evaluation, and calibration pipeline for LeafScan AI."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.utils.class_weight import compute_class_weight

from dataset import (
    DEFAULT_IMG_SIZE,
    leakage_free_split,
    make_tf_dataset,
    save_label_map,
    validate_and_index_dataset,
)
from model import (
    apply_temperature_scaling,
    build_leafscan_model,
    expected_calibration_error,
    extract_logits_model,
    fit_temperature,
    unfreeze_top_layers,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.train")


def save_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: List[str],
    output_path: Path,
    title: str,
) -> None:
    """Render and save a confusion matrix heatmap."""
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
    fig_size = max(8, min(28, int(len(class_names) * 0.6)))
    plt.figure(figsize=(fig_size, fig_size))
    sns.heatmap(
        cm,
        annot=len(class_names) <= 20,
        fmt="d",
        cmap="Greens",
        xticklabels=class_names,
        yticklabels=class_names,
    )
    plt.title(title)
    plt.ylabel("True Label")
    plt.xlabel("Predicted Label")
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150)
    plt.close()


def evaluate_split(
    logits_model: tf.keras.Model,
    ds: tf.data.Dataset,
    y_true: np.ndarray,
    class_names: List[str],
    temperature: float,
    output_dir: Path,
    split_name: str,
) -> Dict:
    """Evaluate logits model on a dataset split with calibration and per-class metrics."""
    logits = logits_model.predict(ds, verbose=0)
    raw_probs = apply_temperature_scaling(logits, 1.0)
    cal_probs = apply_temperature_scaling(logits, temperature)

    y_pred = np.argmax(cal_probs, axis=1)
    report = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    save_confusion_matrix(
        y_true,
        y_pred,
        class_names,
        output_dir / f"confusion_matrix_{split_name}.png",
        title=f"LeafScan AI Confusion Matrix ({split_name})",
    )

    return {
        "split": split_name,
        "num_samples": int(len(y_true)),
        "accuracy": float(report["accuracy"]),
        "macro_precision": float(report["macro avg"]["precision"]),
        "macro_recall": float(report["macro avg"]["recall"]),
        "macro_f1": float(report["macro avg"]["f1-score"]),
        "weighted_f1": float(report["weighted avg"]["f1-score"]),
        "ece_before_calibration": expected_calibration_error(raw_probs, y_true),
        "ece_after_calibration": expected_calibration_error(cal_probs, y_true),
        "per_class": {k: v for k, v in report.items() if k in class_names},
    }


def evaluate_real_world_dir(
    logits_model: tf.keras.Model,
    real_world_dir: Optional[Path],
    class_to_idx: Dict[str, int],
    class_names: List[str],
    temperature: float,
    img_size: tuple,
    batch_size: int,
    output_dir: Path,
) -> Optional[Dict]:
    """Evaluate model on an independent real-world leaf dataset if provided."""
    if real_world_dir is None or not real_world_dir.exists():
        logger.info("No real-world evaluation directory provided/found; skipping real-world eval.")
        return None

    rw_paths, rw_labels = [], []
    for class_name, idx in class_to_idx.items():
        cdir = real_world_dir / class_name
        if not cdir.exists():
            continue
        for p in sorted(cdir.rglob("*")):
            if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
                rw_paths.append(str(p))
                rw_labels.append(idx)

    if not rw_paths:
        logger.warning("Real-world directory %s had no matching class images.", real_world_dir)
        return None

    rw_ds = make_tf_dataset(rw_paths, rw_labels, img_size=img_size, batch_size=batch_size, shuffle=False, augment=False)
    return evaluate_split(
        logits_model,
        rw_ds,
        np.array(rw_labels),
        class_names,
        temperature,
        output_dir,
        "real_world",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Train LeafScan AI MobileNetV3 plant disease classifier.")
    parser.add_argument("--data-dir", type=Path, required=True, help="Path to PlantVillage-structured dataset.")
    parser.add_argument("--real-world-dir", type=Path, default=None, help="Optional real-world test dataset dir.")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts"), help="Output directory for models & metrics.")
    parser.add_argument("--epochs-head", type=int, default=10)
    parser.add_argument("--epochs-finetune", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr-head", type=float, default=1e-3)
    parser.add_argument("--lr-finetune", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    tf.keras.utils.set_random_seed(args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    paths, labels, groups, class_to_idx = validate_and_index_dataset(args.data_dir)
    class_names = [k for k, _ in sorted(class_to_idx.items(), key=lambda kv: kv[1])]
    save_label_map(class_to_idx, args.output_dir / "labels.json")

    splits = leakage_free_split(paths, labels, groups, seed=args.seed)
    train_paths, train_labels = splits["train"]
    val_paths, val_labels = splits["val"]
    test_paths, test_labels = splits["test"]

    logger.info(
        "Split sizes -> train: %d, val: %d, test: %d",
        len(train_paths),
        len(val_paths),
        len(test_paths),
    )

    train_ds = make_tf_dataset(
        train_paths, train_labels, img_size=DEFAULT_IMG_SIZE, batch_size=args.batch_size,
        shuffle=True, augment=True, seed=args.seed
    )
    val_ds = make_tf_dataset(
        val_paths, val_labels, img_size=DEFAULT_IMG_SIZE, batch_size=args.batch_size,
        shuffle=False, augment=False
    )
    test_ds = make_tf_dataset(
        test_paths, test_labels, img_size=DEFAULT_IMG_SIZE, batch_size=args.batch_size,
        shuffle=False, augment=False
    )

    unique_classes = np.unique(train_labels)
    weights = compute_class_weight(class_weight="balanced", classes=unique_classes, y=np.array(train_labels))
    class_weight = {int(c): float(w) for c, w in zip(unique_classes, weights)}

    model, base_model = build_leafscan_model(num_classes=len(class_names), img_size=DEFAULT_IMG_SIZE)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=args.lr_head),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True),
        tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(args.output_dir / "best_model.keras"),
            monitor="val_loss",
            save_best_only=True,
        ),
    ]

    logger.info("Phase 1: Training classification head...")
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs_head,
        class_weight=class_weight,
        callbacks=callbacks,
    )

    logger.info("Phase 2: Fine-tuning top MobileNetV3 layers...")
    unfreeze_top_layers(base_model, fine_tune_from=-40)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=args.lr_finetune),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs_finetune,
        class_weight=class_weight,
        callbacks=callbacks,
    )

    best_model = tf.keras.models.load_model(args.output_dir / "best_model.keras")
    logits_model = extract_logits_model(best_model)

    logger.info("Calibrating confidence using temperature scaling on validation split...")
    val_logits = logits_model.predict(val_ds, verbose=0)
    temperature = fit_temperature(val_logits, np.array(val_labels))
    (args.output_dir / "calibration.json").write_text(
        json.dumps({"temperature": temperature}, indent=2),
        encoding="utf-8",
    )

    test_metrics = evaluate_split(
        logits_model, test_ds, np.array(test_labels), class_names, temperature, args.output_dir, "test"
    )
    rw_metrics = evaluate_real_world_dir(
        logits_model,
        args.real_world_dir,
        class_to_idx,
        class_names,
        temperature,
        DEFAULT_IMG_SIZE,
        args.batch_size,
        args.output_dir,
    )

    summary = {
        "num_classes": len(class_names),
        "classes": class_names,
        "temperature": temperature,
        "test_metrics": test_metrics,
        "real_world_metrics": rw_metrics,
    }
    (args.output_dir / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("Training complete. Measured test accuracy: %.4f", test_metrics["accuracy"])


if __name__ == "__main__":
    main()
