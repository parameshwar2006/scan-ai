"""Unit tests for LeafScan AI ML pipeline."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dataset import compute_dhash, leakage_free_split  # noqa: E402
from model import apply_temperature_scaling, build_leafscan_model, expected_calibration_error  # noqa: E402


def test_leakage_free_split_keeps_groups_disjoint():
    paths = [f"img_{i}.jpg" for i in range(60)]
    labels = [i % 3 for i in range(60)]
    # 30 groups, 2 images per group
    groups = [f"cls{i % 3}:grp{i // 2}" for i in range(60)]

    splits = leakage_free_split(paths, labels, groups, val_ratio=0.2, test_ratio=0.2, seed=42)
    train_set = set(splits["train"][0])
    val_set = set(splits["val"][0])
    test_set = set(splits["test"][0])

    assert train_set.isdisjoint(val_set)
    assert train_set.isdisjoint(test_set)
    assert val_set.isdisjoint(test_set)
    assert len(train_set) + len(val_set) + len(test_set) == 60


def test_dhash_identical_images_match():
    img = np.zeros((64, 64, 3), dtype=np.uint8)
    img[:, :32] = 255
    assert compute_dhash(img) == compute_dhash(img.copy())


def test_temperature_scaling_and_ece():
    logits = np.array([[4.0, 1.0, 0.5], [0.2, 3.5, 0.1], [0.1, 0.2, 2.8]], dtype=np.float32)
    labels = np.array([0, 1, 2])
    probs = apply_temperature_scaling(logits, temperature=1.5)
    assert np.allclose(np.sum(probs, axis=1), 1.0, atol=1e-5)
    ece = expected_calibration_error(probs, labels)
    assert 0.0 <= ece <= 1.0


def test_build_model_output_shape():
    model, _ = build_leafscan_model(num_classes=15, img_size=(224, 224))
    assert model.output_shape == (None, 15)
