"""Prepare leakage-free stratified train/validation/test splits from validated images."""

from __future__ import annotations

import argparse
import json
import logging
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import numpy as np
from sklearn.model_selection import StratifiedShuffleSplit

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.prepare")


def create_leakage_free_splits(
    processed_dir: Path,
    splits_dir: Path,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> Dict:
    """Split dataset into train/val/test keeping perceptual-hash groups in the same split."""
    manifest_path = processed_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}. Run validate_dataset.py first.")

    manifest: List[Dict[str, str]] = json.loads(manifest_path.read_text(encoding="utf-8"))
    group_to_items: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    group_label: Dict[str, str] = {}

    for item in manifest:
        group_to_items[item["group"]].append(item)
        group_label[item["group"]] = item["label"]

    unique_groups = list(group_to_items.keys())
    unique_labels = np.array([group_label[g] for g in unique_groups])

    holdout_ratio = val_ratio + test_ratio
    sss_outer = StratifiedShuffleSplit(n_splits=1, test_size=holdout_ratio, random_state=seed)
    train_idx, holdout_idx = next(sss_outer.split(unique_groups, unique_labels))

    holdout_groups = [unique_groups[i] for i in holdout_idx]
    holdout_labels = unique_labels[holdout_idx]

    rel_test = test_ratio / holdout_ratio
    sss_inner = StratifiedShuffleSplit(n_splits=1, test_size=rel_test, random_state=seed)
    val_sub_idx, test_sub_idx = next(sss_inner.split(holdout_groups, holdout_labels))

    split_groups = {
        "train": {unique_groups[i] for i in train_idx},
        "val": {holdout_groups[i] for i in val_sub_idx},
        "test": {holdout_groups[i] for i in test_sub_idx},
    }

    assert split_groups["train"].isdisjoint(split_groups["val"])
    assert split_groups["train"].isdisjoint(split_groups["test"])
    assert split_groups["val"].isdisjoint(split_groups["test"])

    counts = {"train": 0, "val": 0, "test": 0}
    for split_name, groups in split_groups.items():
        for g in groups:
            for item in group_to_items[g]:
                src = Path(item["path"])
                dest = splits_dir / split_name / item["label"] / src.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    shutil.copy2(src, dest)
                counts[split_name] += 1

    class_names = sorted({item["label"] for item in manifest})
    label_map = {str(i): name for i, name in enumerate(class_names)}
    splits_dir.mkdir(parents=True, exist_ok=True)
    (splits_dir / "labels.json").write_text(json.dumps(label_map, indent=2), encoding="utf-8")
    (splits_dir / "split_summary.json").write_text(json.dumps(counts, indent=2), encoding="utf-8")
    logger.info("Leakage-free splits created -> train: %d, val: %d, test: %d", counts["train"], counts["val"], counts["test"])
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Create leakage-free train/val/test splits.")
    parser.add_argument("--processed-dir", type=Path, default=Path("datasets/processed"))
    parser.add_argument("--splits-dir", type=Path, default=Path("datasets/splits"))
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--clean", action="store_true", help="Clear splits_dir before splitting.")
    args = parser.parse_args()
    if args.clean and args.splits_dir.exists():
        shutil.rmtree(args.splits_dir)
    create_leakage_free_splits(args.processed_dir, args.splits_dir, args.val_ratio, args.test_ratio, args.seed)


if __name__ == "__main__":
    main()
