"""Download publicly available plant leaf disease datasets from legitimate sources.

Supported sources (no paid APIs):
1. GitHub (no credentials required):
   - PlantVillage color dataset (spMohanty/PlantVillage-Dataset)
   - PlantDoc real-world dataset (pratikkayal/PlantDoc-Dataset)
2. TensorFlow Datasets (`--extra-tfds`):
   - plant_village, citrus_leaves, beans
3. Hugging Face Hub (`--sources huggingface`)
4. Kaggle CLI (`--sources plantvillage_kaggle plant_pathology_2020`, requires ~/.kaggle/kaggle.json)
"""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from typing import List

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("leafscan.download")

GITHUB_ARCHIVES = {
    "plantvillage": "https://github.com/spMohanty/PlantVillage-Dataset/archive/refs/heads/master.zip",
    "plantdoc": "https://github.com/pratikkayal/PlantDoc-Dataset/archive/refs/heads/master.zip",
}

KAGGLE_DATASETS = {
    "plantvillage_kaggle": "abdallahalidev/plantvillage-dataset",
    "plant_pathology_2020": "c/plant-pathology-2020-fgvc7",
}

TFDS_DATASETS = ["plant_village", "citrus_leaves", "beans"]


def download_github_zip(name: str, url: str, raw_dir: Path) -> Path:
    """Download and extract a public GitHub dataset archive."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    zip_path = raw_dir / f"{name}.zip"
    extract_dir = raw_dir / name

    if extract_dir.exists() and any(extract_dir.iterdir()):
        logger.info("Dataset '%s' already extracted at %s", name, extract_dir)
        return extract_dir

    logger.info("Downloading %s from %s ...", name, url)
    urllib.request.urlretrieve(url, zip_path)
    logger.info("Extracting %s ...", zip_path)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    zip_path.unlink(missing_ok=True)
    return extract_dir


def download_tfds_datasets(raw_dir: Path) -> None:
    """Download public plant leaf datasets from TensorFlow Datasets into class folders."""
    import tensorflow_datasets as tfds
    from PIL import Image

    for ds_name in TFDS_DATASETS:
        dest_root = raw_dir / "tfds" / ds_name
        if dest_root.exists() and any(dest_root.iterdir()):
            logger.info("TFDS '%s' already exported at %s", ds_name, dest_root)
            continue
        try:
            logger.info("Downloading TFDS dataset '%s' ...", ds_name)
            ds, info = tfds.load(ds_name, split="train", as_supervised=True, with_info=True)
            label_names = info.features["label"].names
            for idx, (img_t, lbl_t) in enumerate(tfds.as_numpy(ds)):
                cls_name = label_names[int(lbl_t)].replace("/", "_")
                cls_dir = dest_root / cls_name
                cls_dir.mkdir(parents=True, exist_ok=True)
                Image.fromarray(img_t).convert("RGB").save(cls_dir / f"{ds_name}_{idx:05d}.jpg", format="JPEG")
            logger.info("Exported TFDS '%s' to %s", ds_name, dest_root)
        except Exception as exc:
            logger.warning("Skipping TFDS '%s': %s", ds_name, exc)


def download_kaggle_dataset(slug: str, dest_dir: Path) -> None:
    """Download a Kaggle dataset using the user's configured ~/.kaggle/kaggle.json."""
    kaggle_exe = shutil.which("kaggle")
    if not kaggle_exe:
        raise RuntimeError("Kaggle CLI not found. Install `kaggle` and place kaggle.json in ~/.kaggle/.")

    dest_dir.mkdir(parents=True, exist_ok=True)
    cmd = [kaggle_exe, "competitions" if slug.startswith("c/") else "datasets", "download"]
    if slug.startswith("c/"):
        cmd.extend(["-c", slug[2:], "-p", str(dest_dir)])
    else:
        cmd.extend(["-d", slug, "-p", str(dest_dir), "--unzip"])

    logger.info("Running: %s", " ".join(cmd))
    subprocess.run(cmd, check=True)


def download_huggingface_dataset(repo_id: str, dest_dir: Path) -> None:
    """Download a public Hugging Face image-classification dataset into class folders."""
    from datasets import load_dataset

    logger.info("Loading Hugging Face dataset '%s' ...", repo_id)
    ds = load_dataset(repo_id)
    dest_dir.mkdir(parents=True, exist_ok=True)

    for split_name, split_ds in ds.items():
        label_feat = split_ds.features.get("label") or split_ds.features.get("labels")
        for idx, row in enumerate(split_ds):
            img = row.get("image")
            lbl = row.get("label") if "label" in row else row.get("labels")
            if img is None or lbl is None:
                continue
            cls_name = label_feat.int2str(lbl) if hasattr(label_feat, "int2str") else str(lbl)
            cls_dir = dest_dir / cls_name.replace("/", "_")
            cls_dir.mkdir(parents=True, exist_ok=True)
            img.convert("RGB").save(cls_dir / f"{split_name}_{idx}.jpg", format="JPEG")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download public plant disease datasets for LeafScan AI.")
    parser.add_argument("--raw-dir", type=Path, default=Path("datasets/raw"))
    parser.add_argument("--plantdoc", action="store_true", help="Include PlantDoc real-world leaf dataset.")
    parser.add_argument("--extra-tfds", action="store_true", help="Include TensorFlow Datasets (plant_village, citrus_leaves, beans).")
    parser.add_argument(
        "--sources",
        nargs="+",
        default=["plantvillage"],
        choices=["plantvillage", "plantdoc", "plantvillage_kaggle", "plant_pathology_2020", "huggingface"],
    )
    parser.add_argument("--hf-repo", type=str, default="GVjahnavi/PlantVillage_dataset")
    args = parser.parse_args()

    sources: List[str] = list(dict.fromkeys(args.sources + (["plantdoc"] if args.plantdoc else [])))
    for src in sources:
        try:
            if src in GITHUB_ARCHIVES:
                download_github_zip(src, GITHUB_ARCHIVES[src], args.raw_dir)
            elif src in KAGGLE_DATASETS:
                download_kaggle_dataset(KAGGLE_DATASETS[src], args.raw_dir / src)
            elif src == "huggingface":
                download_huggingface_dataset(args.hf_repo, args.raw_dir / "huggingface")
        except Exception as exc:
            logger.error("Failed to download '%s': %s", src, exc)

    if args.extra_tfds:
        download_tfds_datasets(args.raw_dir)


if __name__ == "__main__":
    main()
