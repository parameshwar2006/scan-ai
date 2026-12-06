"""Multi-architecture training, comparison, and checkpoint-resumable pipeline for LeafScan AI."""

from __future__ import annotations

import argparse
import json
import logging
import os
import platform
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
import yaml
from sklearn.metrics import classification_report
from sklearn.utils.class_weight import compute_class_weight

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.train")


def log_hardware_environment() -> None:
    gpus = tf.config.list_physical_devices("GPU")
    logger.info("System: %s | Python: %s | TensorFlow: %s", platform.platform(), platform.python_version(), tf.__version__)
    logger.info("Detected GPUs: %s | CPU threads: %s", gpus if gpus else "None (CPU training)", os.cpu_count())


def build_architecture(arch_name: str, num_classes: int, img_size: Tuple[int, int]) -> Tuple[tf.keras.Model, tf.keras.Model | None]:
    inputs = tf.keras.Input(shape=(img_size[0], img_size[1], 3), name="leaf_image")
    aug = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal_and_vertical"),
            tf.keras.layers.RandomRotation(0.15),
            tf.keras.layers.RandomZoom(0.15),
            tf.keras.layers.RandomContrast(0.2),
        ],
        name="augmentation",
    )
    x = aug(inputs)

    if arch_name == "mobilenet_v3":
        base = tf.keras.applications.MobileNetV3Large(
            input_shape=(img_size[0], img_size[1], 3),
            include_top=False,
            weights="imagenet",
            include_preprocessing=True,
        )
        base.trainable = False
        feat = base(x, training=False)
    elif arch_name == "efficientnet_b0":
        base = tf.keras.applications.EfficientNetB0(
            input_shape=(img_size[0], img_size[1], 3),
            include_top=False,
            weights="imagenet",
        )
        base.trainable = False
        feat = base(x, training=False)
    elif arch_name == "resnet50":
        base = tf.keras.applications.ResNet50(
            input_shape=(img_size[0], img_size[1], 3),
            include_top=False,
            weights="imagenet",
        )
        base.trainable = False
        x_pre = tf.keras.applications.resnet50.preprocess_input(x)
        feat = base(x_pre, training=False)
    elif arch_name == "custom_cnn":
        base = None
        y = tf.keras.layers.Rescaling(1.0 / 255.0)(x)
        for filters in (32, 64, 128, 256):
            y = tf.keras.layers.Conv2D(filters, 3, padding="same", activation="relu")(y)
            y = tf.keras.layers.BatchNormalization()(y)
            y = tf.keras.layers.MaxPooling2D()(y)
        feat = y
    else:
        raise ValueError(f"Unsupported architecture: {arch_name}")

    head = tf.keras.layers.GlobalAveragePooling2D(name="gap")(feat)
    head = tf.keras.layers.BatchNormalization(name="head_bn")(head)
    head = tf.keras.layers.Dropout(0.3, name="head_dropout")(head)
    logits = tf.keras.layers.Dense(num_classes, name="logits")(head)
    probs = tf.keras.layers.Activation("softmax", name="probabilities")(logits)
    return tf.keras.Model(inputs=inputs, outputs=probs, name=f"leafscan_{arch_name}"), base


def fit_temperature(logits: np.ndarray, labels: np.ndarray, steps: int = 250) -> float:
    temp = tf.Variable(1.0, dtype=tf.float32)
    opt = tf.keras.optimizers.Adam(0.01)
    l_t = tf.constant(logits, dtype=tf.float32)
    y_t = tf.constant(labels, dtype=tf.int32)
    for _ in range(steps):
        with tf.GradientTape() as tape:
            loss = tf.reduce_mean(tf.nn.sparse_softmax_cross_entropy_with_logits(labels=y_t, logits=l_t / tf.maximum(temp, 1e-3)))
        grads = tape.gradient(loss, [temp])
        opt.apply_gradients(zip(grads, [temp]))
        temp.assign(tf.clip_by_value(temp, 0.2, 10.0))
    return float(temp.numpy())


def plot_history(histories: Dict[str, Dict[str, List[float]]], eval_dir: Path) -> None:
    eval_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(9, 5))
    for arch, h in histories.items():
        plt.plot(h["accuracy"], label=f"{arch} train")
        plt.plot(h["val_accuracy"], linestyle="--", label=f"{arch} val")
    plt.title("Training & Validation Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(eval_dir / "training_accuracy.png", dpi=150)
    plt.close()

    plt.figure(figsize=(9, 5))
    for arch, h in histories.items():
        plt.plot(h["loss"], label=f"{arch} train")
        plt.plot(h["val_loss"], linestyle="--", label=f"{arch} val")
    plt.title("Training & Validation Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(eval_dir / "training_loss.png", dpi=150)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Train & compare plant leaf disease detection models.")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--architectures", nargs="+", default=None)
    args = parser.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    log_hardware_environment()
    tf.keras.utils.set_random_seed(cfg["project"]["seed"])

    splits_dir = Path(cfg["data"]["splits_dir"])
    img_size = tuple(cfg["data"]["img_size"])
    batch_size = int(cfg["training"]["batch_size"])
    models_dir = Path(cfg["export"]["models_dir"])
    ckpt_dir = models_dir / "checkpoints"
    eval_dir = Path(cfg["evaluation"]["output_dir"])
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    train_ds = tf.keras.utils.image_dataset_from_directory(
        splits_dir / "train", image_size=img_size, batch_size=batch_size, label_mode="int", shuffle=True, seed=cfg["project"]["seed"]
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        splits_dir / "val", image_size=img_size, batch_size=batch_size, label_mode="int", shuffle=False
    )

    class_names = train_ds.class_names
    label_map = {str(i): name for i, name in enumerate(class_names)}
    (models_dir / "labels.json").write_text(json.dumps(label_map, indent=2), encoding="utf-8")

    train_labels = np.concatenate([y.numpy() for _, y in train_ds], axis=0)
    val_labels = np.concatenate([y.numpy() for _, y in val_ds], axis=0)
    unique_cls = np.unique(train_labels)
    cw = compute_class_weight("balanced", classes=unique_cls, y=train_labels)
    class_weight = {int(c): float(w) for c, w in zip(unique_cls, cw)}

    train_ds = train_ds.prefetch(tf.data.AUTOTUNE)
    val_ds = val_ds.prefetch(tf.data.AUTOTUNE)

    archs = args.architectures or cfg["training"]["architectures"]
    comparison: List[Dict] = []
    all_histories: Dict[str, Dict[str, List[float]]] = {}
    best_arch = None
    best_f1 = -1.0

    for arch in archs:
        logger.info("=== Training architecture: %s ===", arch)
        arch_ckpt = ckpt_dir / f"{arch}_best.keras"
        model, base = build_architecture(arch, len(class_names), img_size)
        model.compile(
            optimizer=tf.keras.optimizers.Adam(cfg["training"]["lr_head"]),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        cbs = [
            tf.keras.callbacks.EarlyStopping(monitor="val_loss", patience=cfg["training"]["early_stopping_patience"], restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=cfg["training"]["reduce_lr_patience"], min_lr=1e-6),
            tf.keras.callbacks.ModelCheckpoint(str(arch_ckpt), monitor="val_loss", save_best_only=True),
        ]

        h1 = model.fit(train_ds, validation_data=val_ds, epochs=cfg["training"]["epochs_head"], class_weight=class_weight, callbacks=cbs)
        hist = {k: list(map(float, v)) for k, v in h1.history.items()}

        if base is not None:
            base.trainable = True
            for layer in base.layers[:-35]:
                layer.trainable = False
            for layer in base.layers[-35:]:
                if isinstance(layer, tf.keras.layers.BatchNormalization):
                    layer.trainable = False
            model.compile(
                optimizer=tf.keras.optimizers.Adam(cfg["training"]["lr_finetune"]),
                loss="sparse_categorical_crossentropy",
                metrics=["accuracy"],
            )
            h2 = model.fit(train_ds, validation_data=val_ds, epochs=cfg["training"]["epochs_finetune"], class_weight=class_weight, callbacks=cbs)
            for k, v in h2.history.items():
                hist.setdefault(k, []).extend(map(float, v))

        all_histories[arch] = hist
        loaded = tf.keras.models.load_model(arch_ckpt)
        t0 = time.perf_counter()
        val_probs = loaded.predict(val_ds, verbose=0)
        elapsed_ms = ((time.perf_counter() - t0) * 1000.0) / max(1, len(val_labels))
        val_pred = np.argmax(val_probs, axis=1)

        rep = classification_report(val_labels, val_pred, target_names=class_names, output_dict=True, zero_division=0)
        size_mb = arch_ckpt.stat().st_size / (1024 * 1024)
        entry = {
            "architecture": arch,
            "val_accuracy": float(rep["accuracy"]),
            "macro_precision": float(rep["macro avg"]["precision"]),
            "macro_recall": float(rep["macro avg"]["recall"]),
            "macro_f1": float(rep["macro avg"]["f1-score"]),
            "model_size_mb": round(size_mb, 2),
            "inference_ms_per_image": round(elapsed_ms, 2),
        }
        comparison.append(entry)
        logger.info("Result %s -> val_acc=%.4f, macro_f1=%.4f, size=%.2fMB, latency=%.2fms",
                    arch, entry["val_accuracy"], entry["macro_f1"], entry["model_size_mb"], entry["inference_ms_per_image"])

        if entry["macro_f1"] > best_f1:
            best_f1 = entry["macro_f1"]
            best_arch = arch

    plot_history(all_histories, eval_dir)
    (eval_dir / "model_comparison.json").write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    # Promote best model & fit temperature calibration
    best_model = tf.keras.models.load_model(ckpt_dir / f"{best_arch}_best.keras")
    best_model.save(cfg["export"]["keras_path"])
    best_model.export(cfg["export"]["saved_model_dir"])

    logits_model = tf.keras.Model(inputs=best_model.input, outputs=best_model.get_layer("logits").output)
    val_logits = logits_model.predict(val_ds, verbose=0)
    temp = fit_temperature(val_logits, val_labels)
    (models_dir / "calibration.json").write_text(json.dumps({"temperature": temp, "selected_architecture": best_arch}, indent=2), encoding="utf-8")
    logger.info("Selected best model: %s (macro F1=%.4f, temperature=%.3f)", best_arch, best_f1, temp)


if __name__ == "__main__":
    main()
