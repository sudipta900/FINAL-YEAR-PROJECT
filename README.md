# Lumina XAI

**Explainable Deep Learning Framework for Automated Disease Detection from Medical Images** is an academic chest X-ray research prototype. It uses a MobileNetV2 binary classifier (NORMAL/PNEUMONIA) and Grad-CAM, with a FastAPI inference service and the existing React/Vite interface.

> This application is an academic research prototype. Its predictions are not medical diagnoses and must not replace professional medical advice. Model confidence is not a clinically validated disease probability.

## Project status

The application code and training pipeline are ready. No trained model, evaluation metrics, Kaggle data, or deployment is bundled or claimed. Until you train the model and install `Backend/models/lumina_model.keras`, `/api/predict` returns HTTP 503 and the UI displays that the model is unavailable.

## Architecture

```text
React/Vite (Frontend) → FastAPI (Backend) → MobileNetV2 → Grad-CAM
                                      ↘ metrics and model metadata
Kaggle Chest X-Ray Images (Pneumonia) → ML audit/train/evaluate → Backend/models
```

## Stack and data

- Frontend: React 19, Vite, React Router, Tailwind CSS, Recharts.
- Backend: FastAPI, Pillow, NumPy, TensorFlow CPU.
- ML: MobileNetV2 transfer learning, scikit-learn, Matplotlib.
- Dataset: [Kaggle Chest X-Ray Images (Pneumonia)](https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia), classes NORMAL and PNEUMONIA.
- Input: JPEG/PNG, converted to RGB, resized to 224 × 224, MobileNetV2 preprocessing applied once.

The classifier has a pretrained MobileNetV2 convolutional base, global average pooling, Dense(128, ReLU), Dropout(0.3), and Dense(1, sigmoid). Augmentation is training-only. Class weights, early stopping, best-checkpoint saving, and learning-rate reduction are used. Optional fine-tuning unfreezes the last 30 backbone layers.

## Local development (Windows PowerShell)

1. Download/authenticate with Kaggle privately (KaggleHub uses your local Kaggle credentials; never commit `kaggle.json`). Install ML dependencies with `python -m pip install -r ML/requirements.txt`.
2. Run `python ML/download_dataset.py`; it detects existing data, validates image readability, reports class counts, and refuses cross-split duplicate images.
3. Train: `python ML/train.py --epochs 10` (optional `--fine-tune`). The provided test split is not used for fitting.
4. Evaluate: `python ML/evaluate.py`. Actual metrics are written to `Backend/models/metrics.json`; plots/reports go to `ML/results/`.
5. Backend: `cd Backend`; `python -m venv .venv`; ` .\.venv\Scripts\Activate.ps1`; `python -m pip install -r requirements.txt`; `python -m uvicorn main:app --reload --port 8000`. Interactive API docs: http://localhost:8000/docs.
6. Frontend: copy `Frontend/.env.example` to `Frontend/.env.local` (or `.env`) and set `VITE_API_BASE_URL=http://localhost:8000`; from `Frontend`, use the existing package manager (`pnpm install` and `pnpm dev`, or `npm install` and `npm run dev`). The Vite dev server uses port 3000.

The model files are ignored by Git. For Colab, use `ML/train_colab.ipynb`, download `lumina_model.keras`, `class_names.json`, `model_metadata.json`, and `metrics.json`, and copy them into `Backend/models/`. Ensure model version consistency and keep credentials private.

## API

`GET /`, `/health`, `/api/model-info`, `/api/metrics`; `POST /api/predict` and `/api/explain` accept multipart `file`. Uploads are limited to 10 MB and only JPEG/PNG are accepted. Images are processed in memory, not persisted. CORS origins are configured by `ALLOWED_ORIGINS`. Prediction response includes both binary class scores, confidence, Grad-CAM heatmap/overlay (Base64), inference duration, and a disclaimer. See `docs/API_DOCUMENTATION.md`.

## Render deployment

`render.yaml` configures a separate Python web service rooted at `Backend`. Set `ALLOWED_ORIGINS` to the deployed frontend URL. The trained model must be available at `Backend/models/lumina_model.keras` (or configure `MODEL_PATH`). Model artifacts are excluded from Git; use a private, checksum-verified artifact download in the service build if the artifact exceeds Git hosting limits. No deployment has been performed or verified here. TensorFlow CPU memory requirements depend on the Render instance; test the selected plan before production use.

## Limitations and next steps

This is a two-class chest X-ray academic prototype; MRI/CT, other diseases, clinical use, and treatment advice are unsupported. Grad-CAM reflects model attention and is not a confirmed lesion. The dataset can contain source-specific bias and is not a substitute for external clinical validation. History is not persisted, model evaluation plots are generated during evaluation, and no pretrained weights are committed. Future work: external validation, subgroup/bias analysis, calibrated uncertainty, secure deployment, and clinician-led evaluation.

See `docs/ARCHITECTURE.md`, `docs/TRAINING_GUIDE.md`, `docs/DEPLOYMENT_GUIDE.md`, and `docs/PROJECT_VIVA.md`.
