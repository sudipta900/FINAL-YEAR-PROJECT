"""Lumina XAI FastAPI service. Educational research prototype only."""
import json
import logging
import time
import gc
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from config import ALLOWED_ORIGINS, DEFAULT_MODEL_ID, MAX_UPLOAD_BYTES, MODEL_ARTIFACTS, MODEL_DIR, MODEL_VERSION, METRICS_PATH
from gradcam import explain
from predict import load_artifacts, predict_probability
from preprocessing import InvalidImage, open_image, preprocess_image
from schemas import HealthResponse, ModelInfo, PredictionResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("lumina")
_MODEL_SWITCH_LOCK = threading.RLock()
DISCLAIMER = "This application is an academic research prototype. Its predictions are not medical diagnoses and must not replace professional medical advice."

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        default_artifacts = load_artifacts(DEFAULT_MODEL_ID)
        app.state.models = {DEFAULT_MODEL_ID: default_artifacts}
        app.state.model, app.state.classes, app.state.metadata = default_artifacts
        app.state.current_model_id = DEFAULT_MODEL_ID
        logger.info("Model startup complete; loaded=%s", app.state.model is not None)
    except Exception:
        logger.exception("Model could not be loaded")
        from predict import load_model_config
        app.state.models = {}
        app.state.model, app.state.classes, app.state.metadata = None, ["NORMAL", "PNEUMONIA"], load_model_config()
        app.state.current_model_id = None
    yield

app = FastAPI(title="Lumina XAI API", description="Educational chest X-ray classification and Grad-CAM explanations.", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])

@app.get("/", tags=["status"])
def root(): return {"service": "Lumina XAI API", "docs": "/docs"}

@app.get("/health", response_model=HealthResponse, tags=["status"])
def health(): return HealthResponse(status="ok", model_loaded=app.state.model is not None, model_version=MODEL_VERSION)

@app.get("/api/model-info", response_model=ModelInfo, tags=["model"])
def model_info():
    metadata = app.state.metadata or {}
    return ModelInfo(available=app.state.model is not None, architecture=metadata.get("model_name", metadata.get("architecture", "MobileNetV2")), input_size=metadata.get("input_shape", metadata.get("input_size", [224,224,3])), classes=app.state.classes, version=MODEL_VERSION, metadata=metadata)

@app.get("/api/models", tags=["model"])
def models():
    return {"models": [{"id": model_id, **artifact, "available": (MODEL_DIR / artifact["file"]).is_file()} for model_id, artifact in MODEL_ARTIFACTS.items()]}

@app.get("/api/metrics", tags=["model"])
def metrics():
    config = app.state.metadata or {}
    if not METRICS_PATH.exists():
        if not any(config.get(key) for key in ("validation_accuracy", "validation_precision", "validation_recall", "validation_f1_score")):
            return {"available": False, "message": "Evaluation metrics are unavailable until a model is trained and evaluated."}
        def fraction(value):
            if value is None: return None
            return float(str(value).strip().rstrip("%")) / (100 if "%" in str(value) else 1)
        return {"available": True, "source": "validation", "accuracy": fraction(config.get("validation_accuracy")), "precision": fraction(config.get("validation_precision")), "recall": fraction(config.get("validation_recall")), "f1": fraction(config.get("validation_f1_score")), "test_images": None}
    result = json.loads(METRICS_PATH.read_text())
    history_path = METRICS_PATH.parent / "training_history.json"
    if history_path.exists(): result["training_history"] = json.loads(history_path.read_text())
    return {"available": True, **result}

async def read_upload(file: UploadFile):
    if file.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(415, "Only JPEG and PNG images are supported.")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES: raise HTTPException(413, "Image exceeds the 10 MB upload limit.")
    try: return data, open_image(data)
    except InvalidImage as exc: raise HTTPException(400, str(exc)) from exc

def run_inference(data, image, opacity=0.45, model_id=DEFAULT_MODEL_ID):
    if model_id not in MODEL_ARTIFACTS:
        raise HTTPException(422, "Choose a model from the available pneumonia models.")
    with _MODEL_SWITCH_LOCK:
        if app.state.current_model_id != model_id or model_id not in app.state.models:
            if app.state.current_model_id is not None:
                app.state.models.clear()
                app.state.model = None
                app.state.classes = ["NORMAL", "PNEUMONIA"]
                app.state.metadata = {}
                import tensorflow as tf
                tf.keras.backend.clear_session()
                gc.collect()
            try:
                selected = load_artifacts(model_id)
            except Exception as exc:
                logger.exception("Selected model could not be loaded: %s", model_id)
                raise HTTPException(503, f"The selected model ({MODEL_ARTIFACTS[model_id]['label']}) is unavailable.") from exc
            app.state.models = {model_id: selected}
            app.state.model, app.state.classes, app.state.metadata = selected
            app.state.current_model_id = model_id
        model, classes, metadata = app.state.models[model_id]
        return _predict_with_model(model, classes, metadata, data, image, opacity)

def _predict_with_model(model, classes, metadata, data, image, opacity):
    start = time.perf_counter()
    tensor = preprocess_image(image, metadata)
    pneumonia = predict_probability(model, tensor)
    probabilities = {"NORMAL": 1.0-pneumonia, "PNEUMONIA": pneumonia}
    threshold = float(metadata.get("classification_threshold", 0.5))
    prediction = "PNEUMONIA" if pneumonia >= threshold else "NORMAL"
    result = explain(model, tensor, image, opacity=opacity)
    model_name = metadata.get("model_label", metadata.get("model_name", "MobileNetV2"))
    return PredictionResponse(status="success", prediction=prediction, confidence=probabilities[prediction], probabilities=probabilities, model=model_name, heatmap=result["heatmap"], overlay=result["overlay"], processing_time_ms=round((time.perf_counter()-start)*1000, 2), disclaimer=DISCLAIMER, explanation="Grad-CAM highlights regions that influenced the model. Highlighted areas are model attention, not confirmed disease locations.")

@app.post("/api/predict", response_model=PredictionResponse, tags=["prediction"])
async def predict(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1), model: str = Form(DEFAULT_MODEL_ID)):
    data, image = await read_upload(file)
    try: return run_inference(data, image, opacity, model)
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Inference failed")
        raise HTTPException(500, "Image inference failed.") from exc

@app.post("/api/explain", tags=["prediction"])
async def explain_image(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1), model: str = Form(DEFAULT_MODEL_ID)):
    data, image = await read_upload(file)
    result = run_inference(data, image, opacity, model)
    return {"status": result.status, "prediction": result.prediction, "heatmap": result.heatmap, "overlay": result.overlay, "explanation": result.explanation}
