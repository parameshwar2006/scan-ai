# LeafScan-AI – Reproducible Plant Leaf Disease Training & Inference Pipeline

## 1. Inspected Local Hardware & Software Environment
- **CPU:** Intel(R) Core(TM) Ultra 5 226V (8 cores / 8 logical processors)
- **RAM:** 15.55 GB
- **GPU:** Intel(R) Arc(TM) 130V GPU (8 GB) — *Note: Standard TensorFlow on Windows executes on CPU (no NVIDIA CUDA GPU).*
- **Free Disk Space:** 273.7 GB on `C:`
- **Python Status:** Not currently installed on this machine (`winget` installation of Python 3.11 failed with exit code `50` / `0x32` in the restricted shell).

---

## 2. Project Structure
```text
LeafScan-AI/
├── datasets/
│   ├── raw/                  # Downloaded PlantVillage, PlantDoc, Plant Pathology archives
│   ├── processed/            # Validated, deduplicated images + dataset_stats.json
│   └── splits/               # Leakage-free train / val / test splits
├── models/
│   ├── checkpoints/          # Per-architecture resume checkpoints
│   ├── saved_model/          # TensorFlow SavedModel export
│   ├── leafscan_model.keras  # Best selected Keras model
│   └── leafscan_model.tflite # Optimized FP16 TFLite model for Android
├── training/
│   ├── download_dataset.py   # GitHub (PlantVillage, PlantDoc), Hugging Face, Kaggle CLI
│   ├── validate_dataset.py   # Corrupt removal, SHA-256 & dHash deduplication, class stats
│   ├── prepare_dataset.py    # Leakage-free stratified train/val/test splitting
│   ├── train.py              # Trains & compares MobileNetV3, EfficientNetB0, ResNet50, Custom CNN
│   ├── evaluate.py           # Confusion matrix, classification report, macro F1, latency
│   ├── export_tflite.py      # TFLite export + parity test + --sync to backend/ & mobile/
│   └── predict.py            # CLI inference with UNKNOWN gating & Grad-CAM
├── evaluation/               # Generated plots & reports (after running train.py & evaluate.py)
├── inference/
│   ├── image_preprocessing.py
│   ├── disease_detector.py
│   └── gradcam.py
├── LeafScan_AI_Colab_Train.ipynb  # Free Google Colab GPU training notebook
├── config.yaml
└── requirements.txt
```

---

## 3. Running Training Locally (Windows CPU)

1. Install **Python 3.11** from [python.org](https://www.python.org/downloads/) (check *"Add python.exe to PATH"*).
2. Create and activate a virtual environment:
```powershell
cd "c:\Users\Manoj M\Documents\website\leafscan-ai\LeafScan-AI"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
3. Download, validate, and split datasets:
```powershell
python training/download_dataset.py --sources plantvillage plantdoc
python training/validate_dataset.py
python training/prepare_dataset.py
```
4. Train & compare architectures (use `--architectures mobilenet_v3 custom_cnn` first if training on CPU):
```powershell
python training/train.py --config config.yaml
python training/evaluate.py --config config.yaml
python training/export_tflite.py --config config.yaml --sync
```
5. Test CLI inference with Grad-CAM:
```powershell
python training/predict.py --image path\to\leaf.jpg --gradcam-out evaluation\gradcam_sample.png
```

---

## 4. Free Google Colab GPU Option (Recommended for Full 4-Model Comparison)
If CPU training on all 4 architectures (`MobileNetV3`, `EfficientNetB0`, `ResNet50`, `Custom CNN`) takes too long, upload `LeafScan-AI/` to Google Drive or Colab and run **`LeafScan_AI_Colab_Train.ipynb`** on a free T4 GPU (subject to Google Colab GPU availability and usage limits). Then copy `models/` into `leafscan-ai/backend/models/` and `leafscan-ai/mobile/assets/ml/` (or run `python training/export_tflite.py --sync`).
