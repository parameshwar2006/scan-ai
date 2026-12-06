"""Dataset validation, leakage-free splitting, preprocessing, and augmentation for LeafScan AI."""

from __future__ import annotations

import hashlib
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import tensorflow as tf
from sklearn.model_selection import StratifiedShuffleSplit

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
DEFAULT_IMG_SIZE = (224, 224)


@dataclass(frozen=True)
class DatasetConfig:
    """Configuration for dataset loading and splitting."""

    data_dir: Path
    real_world_dir: Optional[Path] = None
    img_size: Tuple[int, int] = DEFAULT_IMG_SIZE
    batch_size: int = 32
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    seed: int = 42
    min_images_per_class: int = 10


def compute_dhash(image_bgr: np.ndarray, hash_size: int = 8) -> str:
    """Compute a difference hash (dHash) to detect near-duplicate leaf images and prevent split leakage."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if v else "0" for v in diff.flatten())
    return hashlib.sha1(bits.encode("utf-8")).hexdigest()[:16]


def validate_and_index_dataset(
    data_dir: Path,
    min_images_per_class: int = 10,
) -> Tuple[List[str], List[int], List[str], Dict[str, int]]:
    """Scan class subdirectories, validate readable images, and group near-duplicates.

    Returns:
        paths: Validated image file paths.
        labels: Integer class indices aligned with `paths`.
        groups: Perceptual hash group IDs to keep near-duplicates in the same split.
        class_to_idx: Sorted mapping of class folder name -> integer index.
    """
    if not data_dir.exists() or not data_dir.is_dir():
        raise FileNotFoundError(
            f"Dataset directory not found: {data_dir}. "
            "Download PlantVillage and/or licensed real-world plant disease datasets first."
        )

    class_dirs = sorted([d for d in data_dir.iterdir() if d.is_dir() and not d.name.startswith(".")])
    if not class_dirs:
        raise ValueError(f"No class subdirectories found inside {data_dir}")

    class_to_idx: Dict[str, int] = {}
    paths: List[str] = []
    labels: List[int] = []
    groups: List[str] = []
    skipped_corrupt = 0
    seen_exact_hashes = set()
    skipped_exact_dups = 0

    for class_dir in class_dirs:
        candidates = [
            p for p in sorted(class_dir.rglob("*"))
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        valid_for_class: List[Tuple[str, str]] = []

        for img_path in candidates:
            raw_bytes = img_path.read_bytes()
            exact_hash = hashlib.sha256(raw_bytes).hexdigest()
            if exact_hash in seen_exact_hashes:
                skipped_exact_dups += 1
                continue

            arr = np.frombuffer(raw_bytes, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None or img.shape[0] < 32 or img.shape[1] < 32:
                skipped_corrupt += 1
                continue

            seen_exact_hashes.add(exact_hash)
            dhash = compute_dhash(img)
            valid_for_class.append((str(img_path), f"{class_dir.name}:{dhash}"))

        if len(valid_for_class) < min_images_per_class:
            logger.warning(
                "Skipping class '%s': only %d valid images (minimum required: %d)",
                class_dir.name,
                len(valid_for_class),
                min_images_per_class,
            )
            continue

        idx = len(class_to_idx)
        class_to_idx[class_dir.name] = idx
        for p, g in valid_for_class:
            paths.append(p)
            labels.append(idx)
            groups.append(g)

    if not class_to_idx:
        raise ValueError(f"No classes met min_images_per_class={min_images_per_class} in {data_dir}")

    logger.info(
        "Validated %d images across %d classes (skipped %d corrupt, %d exact duplicates).",
        len(paths),
        len(class_to_idx),
        skipped_corrupt,
        skipped_exact_dups,
    )
    return paths, labels, groups, class_to_idx


def leakage_free_split(
    paths: List[str],
    labels: List[int],
    groups: List[str],
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> Dict[str, Tuple[List[str], List[int]]]:
    """Split dataset into train/val/test while keeping perceptual-hash groups together."""
    group_to_indices: Dict[str, List[int]] = defaultdict(list)
    group_label: Dict[str, int] = {}
    for i, (g, lbl) in enumerate(zip(groups, labels)):
        group_to_indices[g].append(i)
        group_label[g] = lbl

    unique_groups = list(group_to_indices.keys())
    unique_group_labels = np.array([group_label[g] for g in unique_groups])

    holdout_ratio = val_ratio + test_ratio
    sss_outer = StratifiedShuffleSplit(n_splits=1, test_size=holdout_ratio, random_state=seed)
    train_g_idx, holdout_g_idx = next(sss_outer.split(unique_groups, unique_group_labels))

    holdout_groups = [unique_groups[i] for i in holdout_g_idx]
    holdout_labels = unique_group_labels[holdout_g_idx]

    relative_test = test_ratio / holdout_ratio
    sss_inner = StratifiedShuffleSplit(n_splits=1, test_size=relative_test, random_state=seed)
    val_sub_idx, test_sub_idx = next(sss_inner.split(holdout_groups, holdout_labels))

    train_groups = {unique_groups[i] for i in train_g_idx}
    val_groups = {holdout_groups[i] for i in val_sub_idx}
    test_groups = {holdout_groups[i] for i in test_sub_idx}

    assert train_groups.isdisjoint(val_groups)
    assert train_groups.isdisjoint(test_groups)
    assert val_groups.isdisjoint(test_groups)

    def gather(selected_groups: set) -> Tuple[List[str], List[int]]:
        out_p, out_l = [], []
        for g in selected_groups:
            for idx in group_to_indices[g]:
                out_p.append(paths[idx])
                out_l.append(labels[idx])
        return out_p, out_l

    return {
        "train": gather(train_groups),
        "val": gather(val_groups),
        "test": gather(test_groups),
    }


def preprocess_image_for_mobilenetv3(image_path: tf.Tensor, img_size: Tuple[int, int]) -> tf.Tensor:
    """Read, decode, resize, and normalize image to [-1, 1] for MobileNetV3."""
    raw = tf.io.read_file(image_path)
    img = tf.io.decode_image(raw, channels=3, expand_animations=False)
    img.set_shape([None, None, 3])
    img = tf.image.resize(img, img_size, method=tf.image.ResizeMethod.BILINEAR)
    img = tf.cast(img, tf.float32)
    # MobileNetV3 expects [0, 255] if include_preprocessing=True, or [-1, 1] otherwise.
    # We keep [0, 255] float32 and let MobileNetV3's built-in preprocessing layer normalize consistently
    # across Keras and TFLite exports.
    return img


def build_augmentation_layer(seed: int = 42) -> tf.keras.Sequential:
    """Create realistic field-condition data augmentation layers."""
    return tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal_and_vertical", seed=seed),
            tf.keras.layers.RandomRotation(0.15, seed=seed),
            tf.keras.layers.RandomZoom(0.15, seed=seed),
            tf.keras.layers.RandomContrast(0.2, seed=seed),
            tf.keras.layers.RandomBrightness(0.2, value_range=(0.0, 255.0), seed=seed),
        ],
        name="leaf_augmentation",
    )


def make_tf_dataset(
    paths: List[str],
    labels: List[int],
    img_size: Tuple[int, int] = DEFAULT_IMG_SIZE,
    batch_size: int = 32,
    shuffle: bool = False,
    augment: bool = False,
    seed: int = 42,
) -> tf.data.Dataset:
    """Create an optimized tf.data.Dataset from file paths and integer labels."""
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if shuffle:
        ds = ds.shuffle(buffer_size=min(len(paths), 4096), seed=seed, reshuffle_each_iteration=True)

    ds = ds.map(
        lambda p, l: (preprocess_image_for_mobilenetv3(p, img_size), l),
        num_parallel_calls=tf.data.AUTOTUNE,
    )
    ds = ds.batch(batch_size)

    if augment:
        aug_layer = build_augmentation_layer(seed=seed)
        ds = ds.map(lambda x, y: (aug_layer(x, training=True), y), num_parallel_calls=tf.data.AUTOTUNE)

    return ds.prefetch(tf.data.AUTOTUNE)


def save_label_map(class_to_idx: Dict[str, int], output_path: Path) -> None:
    """Persist index-to-class mapping as JSON for backend and mobile inference."""
    idx_to_class = {str(v): k for k, v in sorted(class_to_idx.items(), key=lambda kv: kv[1])}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(idx_to_class, indent=2), encoding="utf-8")
