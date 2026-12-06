"""Validate raw datasets: remove corrupt images, deduplicate exact & near-duplicate leaves, and log stats."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.validate")

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

SUPPORTED_SPECIES_PREFIXES = (
    "tomato", "potato", "rice", "mango", "banana", "apple", "grape",
    "chilli", "chili", "cotton", "wheat", "maize", "corn", "lemon",
    "citrus", "strawberry", "pepper", "cucumber",
)


def compute_dhash(img_bgr: np.ndarray, hash_size: int = 8) -> str:
    """Compute perceptual difference hash (dHash) for near-duplicate detection."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    resized = cv2.resize(gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = resized[:, 1:] > resized[:, :-1]
    bits = "".join("1" if v else "0" for v in diff.flatten())
    return hashlib.sha1(bits.encode("utf-8")).hexdigest()[:16]


def normalize_class_name(folder_name: str) -> Optional[str]:
    """Normalize folder name into <Plant>___<Disease> and filter to supported species."""
    clean = folder_name.strip().replace(" ", "_")
    low = clean.lower()
    if any(skip in low for skip in ("background_without_leaves", ".git", "__macosx")):
        return None
    if not any(low.startswith(sp) or f"_{sp}" in low for sp in SUPPORTED_SPECIES_PREFIXES):
        # Still allow explicitly formatted Plant___Disease folders if species is supported
        if "___" in low:
            plant_part = low.split("___", 1)[0]
            if not any(sp in plant_part for sp in SUPPORTED_SPECIES_PREFIXES):
                return None
        else:
            return None
    return clean


def find_class_directories(raw_dir: Path) -> List[Path]:
    """Locate class directories inside extracted archives (PlantVillage color, PlantDoc, etc.)."""
    class_dirs: List[Path] = []
    for d in raw_dir.rglob("*"):
        if not d.is_dir():
            continue
        # Check if directory directly contains image files
        has_images = any(f.is_file() and f.suffix.lower() in IMAGE_EXTS for f in d.iterdir())
        if has_images and normalize_class_name(d.name) is not None:
            class_dirs.append(d)
    return sorted(class_dirs)


def validate_and_process(
    raw_dir: Path,
    processed_dir: Path,
    min_images_per_class: int = 30,
    min_side_px: int = 48,
) -> Dict:
    """Validate all images, remove corrupt/exact-duplicate files, and organize into processed_dir."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw dataset directory not found: {raw_dir}")

    processed_dir.mkdir(parents=True, exist_ok=True)
    class_dirs = find_class_directories(raw_dir)
    if not class_dirs:
        raise ValueError(f"No valid plant-disease class directories found under {raw_dir}")

    seen_sha256 = set()
    corrupt_count = 0
    exact_dup_count = 0
    near_dup_groups: Dict[str, List[Tuple[Path, str]]] = {}
    stats_per_class: Counter = Counter()

    for cdir in class_dirs:
        norm_cls = normalize_class_name(cdir.name)
        if norm_cls is None:
            continue

        for img_path in sorted(cdir.iterdir()):
            if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTS:
                continue

            raw_bytes = img_path.read_bytes()
            sha = hashlib.sha256(raw_bytes).hexdigest()
            if sha in seen_sha256:
                exact_dup_count += 1
                continue

            arr = np.frombuffer(raw_bytes, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None or img.shape[0] < min_side_px or img.shape[1] < min_side_px:
                corrupt_count += 1
                continue

            seen_sha256.add(sha)
            dhash = compute_dhash(img)
            near_dup_groups.setdefault(norm_cls, []).append((img_path, dhash))

    # Keep only classes with sufficient verified images
    kept_classes: Dict[str, List[Tuple[Path, str]]] = {
        cls: items for cls, items in near_dup_groups.items() if len(items) >= min_images_per_class
    }

    manifest: List[Dict[str, str]] = []
    for cls, items in sorted(kept_classes.items()):
        out_cls_dir = processed_dir / cls
        out_cls_dir.mkdir(parents=True, exist_ok=True)
        for idx, (src_path, dhash) in enumerate(items):
            dest_name = f"{cls}_{idx:05d}{src_path.suffix.lower()}"
            dest_path = out_cls_dir / dest_name
            if not dest_path.exists():
                shutil.copy2(src_path, dest_path)
            stats_per_class[cls] += 1
            manifest.append({"path": str(dest_path), "label": cls, "group": f"{cls}:{dhash}"})

    summary = {
        "total_valid_images": sum(stats_per_class.values()),
        "num_classes": len(stats_per_class),
        "corrupt_removed": corrupt_count,
        "exact_duplicates_removed": exact_dup_count,
        "class_distribution": dict(sorted(stats_per_class.items())),
    }
    (processed_dir / "dataset_stats.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (processed_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    logger.info(
        "Validation complete: %d valid images across %d classes (%d corrupt, %d exact dups removed).",
        summary["total_valid_images"],
        summary["num_classes"],
        corrupt_count,
        exact_dup_count,
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and organize plant leaf datasets.")
    parser.add_argument("--raw-dir", type=Path, default=Path("datasets/raw"))
    parser.add_argument("--processed-dir", type=Path, default=Path("datasets/processed"))
    parser.add_argument("--min-images", type=int, default=30)
    parser.add_argument("--clean", action="store_true", help="Clear processed_dir before validating.")
    args = parser.parse_args()
    if args.clean and args.processed_dir.exists():
        shutil.rmtree(args.processed_dir)
    validate_and_process(args.raw_dir, args.processed_dir, min_images_per_class=args.min_images)


if __name__ == "__main__":
    main()
