"""Lumina XAI FastAPI service. Educational research prototype only."""
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from config import ALLOWED_ORIGINS, MAX_UPLOAD_BYTES, MODEL_VERSION, METRICS_PATH, METADATA_PATH
from gradcam import explain
from predict import load_artifacts, predict_probability
from preprocessing import InvalidImage, open_image, preprocess_image
from schemas import HealthResponse, ModelInfo, PredictionResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("lumina")
DISCLAIMER = "This application is an academic research prototype. Its predictions are not medical diagnoses and must not replace professional medical advice."

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.model, app.state.classes, app.state.metadata = load_artifacts()
        logger.info("Model startup complete; loaded=%s", app.state.model is not None)
    except Exception:
        logger.exception("Model could not be loaded")
        app.state.model, app.state.classes, app.state.metadata = None, ["NORMAL", "PNEUMONIA"], {}
    yield

app = FastAPI(title="Lumina XAI API", description="Educational chest X-ray classification and Grad-CAM explanations.", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])

@app.get("/", tags=["status"])
def root(): return {"service": "Lumina XAI API", "docs": "/docs"}

@app.get("/health", response_model=HealthResponse, tags=["status"])
def health(): return HealthResponse(status="ok", model_loaded=app.state.model is not None, model_version=MODEL_VERSION)

@app.get("/api/model-info", response_model=ModelInfo, tags=["model"])
def model_info():
    return ModelInfo(available=app.state.model is not None, architecture="MobileNetV2", input_size=[224,224,3], classes=app.state.classes, version=MODEL_VERSION, metadata=app.state.metadata)

@app.get("/api/metrics", tags=["model"])
def metrics():
    if not METRICS_PATH.exists(): return {"available": False, "message": "Evaluation metrics are unavailable until a model is trained and evaluated."}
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

def run_inference(data, image, opacity=0.45):
    if app.state.model is None: raise HTTPException(503, "The trained model is unavailable. Train and install Backend/models/lumina_model.keras.")
    start = time.perf_counter()
    tensor = preprocess_image(image)
    pneumonia = predict_probability(app.state.model, tensor)
    probabilities = {"NORMAL": 1.0-pneumonia, "PNEUMONIA": pneumonia}
    prediction = max(probabilities, key=probabilities.get)
    result = explain(app.state.model, tensor, image, opacity=opacity)
    return PredictionResponse(status="success", prediction=prediction, confidence=probabilities[prediction], probabilities=probabilities, model="MobileNetV2", heatmap=result["heatmap"], overlay=result["overlay"], processing_time_ms=round((time.perf_counter()-start)*1000, 2), disclaimer=DISCLAIMER, explanation="Grad-CAM highlights regions that influenced the model. Highlighted areas are model attention, not confirmed disease locations.")

@app.post("/api/predict", response_model=PredictionResponse, tags=["prediction"])
async def predict(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1)):
    data, image = await read_upload(file)
    try: return run_inference(data, image, opacity)
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Inference failed")
        raise HTTPException(500, "Image inference failed.") from exc

@app.post("/api/explain", tags=["prediction"])
async def explain_image(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1)):
    data, image = await read_upload(file)
    result = run_inference(data, image, opacity)
    return {"status": result.status, "prediction": result.prediction, "heatmap": result.heatmap, "overlay": result.overlay, "explanation": result.explanation}
