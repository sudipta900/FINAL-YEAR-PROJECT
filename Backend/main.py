"""Lumina XAI FastAPI service. Educational research prototype only."""
import json
import logging
import time
import gc
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Query
from starlette.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from config import ALLOWED_ORIGINS, DEFAULT_MODEL_ID, INFERENCE_RUNTIME, MAX_UPLOAD_BYTES, MODEL_ARTIFACTS, MODEL_DIR, MODEL_VERSION, METRICS_PATH
from gradcam import explain
from predict import load_artifacts, predict_probability
from preprocessing import ImageTooLarge, InvalidImage, open_image, preprocess_image
from schemas import HealthResponse, ModelInfo, PredictionResponse
from memory_monitor import snapshot as memory_snapshot
from medical_validator import ValidatorUnavailable, is_available as validator_is_available, validate_modality

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("lumina")
_MODEL_SWITCH_LOCK = threading.RLock()
_INFERENCE_QUEUE = threading.Condition()
_INFERENCE_ACTIVE = False
_INFERENCE_WAITING = 0
_MAX_QUEUED_INFERENCES = 3
_INFERENCE_QUEUE_TIMEOUT_SECONDS = 120
DISCLAIMER = "This application is an academic research prototype. Its predictions are not medical diagnoses and must not replace professional medical advice."
UNSUPPORTED_IMAGE_MESSAGE = "This image could not be identified as a supported brain MRI or chest X-ray. Please upload a supported medical scan to continue."
UNCERTAIN_IMAGE_MESSAGE = "The system could not confidently validate this scan for analysis. Please upload a clear, supported medical image."
VALIDATOR_UNAVAILABLE_MESSAGE = "The medical image validation service is temporarily unavailable. Please try again shortly."
MODALITY_TESTS = {
    "brain_mri": ("mri", "The uploaded image appears to be a brain MRI scan. Pneumonia analysis requires a chest X-ray. Please switch to the MRI test to continue."),
    "chest_xray": ("pneumonia", "The uploaded image appears to be a chest X-ray. Brain tumor analysis requires a brain MRI scan. Please switch to the Pneumonia test to continue."),
}
RECOMMENDATION = "Share this research result and the original scan with a qualified clinician. Do not use the model output alone to make diagnosis or treatment decisions."

@asynccontextmanager
async def lifespan(app: FastAPI):
    memory_snapshot("fastapi_lifespan_start")
    try:
        if INFERENCE_RUNTIME == "onnx":
            from onnx_runtime import load_sessions
            app.state.onnx_sessions = load_sessions()
            app.state.models = {}
            app.state.model = None
            app.state.classes = ["NORMAL", "PNEUMONIA"]
            app.state.metadata = app.state.onnx_sessions["pneumonia_meta"]
            app.state.current_model_id = DEFAULT_MODEL_ID
            memory_snapshot("onnx_metadata_ready", selected_model_sessions="lazy")
            yield
            return
        if INFERENCE_RUNTIME != "legacy":
            raise ValueError("INFERENCE_RUNTIME must be 'legacy' or 'onnx'.")
        default_artifacts = load_artifacts(DEFAULT_MODEL_ID)
        app.state.models = {DEFAULT_MODEL_ID: default_artifacts}
        app.state.model, app.state.classes, app.state.metadata = default_artifacts
        app.state.current_model_id = DEFAULT_MODEL_ID
        memory_snapshot("pneumonia_model_ready", model=DEFAULT_MODEL_ID)
        logger.info("Model startup complete; loaded=%s", app.state.model is not None)
    except Exception:
        logger.exception("Model could not be loaded")
        # In production ONNX mode, serving with model_loaded=false makes the
        # platform mark a broken deployment healthy and every prediction then
        # fails later. Fail the startup so the dependency/artifact error is
        # visible in Render's deploy logs instead.
        if INFERENCE_RUNTIME == "onnx":
            raise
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
def health():
    rss = cgroup = None
    try:
        import psutil
        rss = psutil.Process().memory_info().rss
    except ImportError:
        try:
            pages = int(Path("/proc/self/statm").read_text().split()[1])
            rss = pages * __import__("os").sysconf("SC_PAGE_SIZE")
        except (OSError, ValueError, AttributeError):
            pass
    for path in (Path("/sys/fs/cgroup/memory.current"), Path("/sys/fs/cgroup/memory/memory.usage_in_bytes")):
        try:
            cgroup = int(path.read_text().strip())
            break
        except (OSError, ValueError):
            continue
    validation_available = validator_is_available()
    if INFERENCE_RUNTIME == "onnx":
        from onnx_runtime import has_loaded_model
        disease_model_loaded = has_loaded_model()
        model_available = ((MODEL_DIR / "pneumonia_inference.onnx").is_file()
                           and (MODEL_DIR.parent / "mri" / "mri_inference.onnx").is_file())
    else:
        disease_model_loaded = app.state.model is not None
        model_available = disease_model_loaded
    return HealthResponse(status="ok", model_loaded=disease_model_loaded, model_available=model_available, validation_available=validation_available, model_version=MODEL_VERSION,
                          process_rss_bytes=rss, cgroup_memory_bytes=cgroup)

@app.get("/api/model-info", response_model=ModelInfo, tags=["model"])
def model_info():
    metadata = app.state.metadata or {}
    available = app.state.model is not None or (INFERENCE_RUNTIME == "onnx" and (MODEL_DIR / "pneumonia_inference.onnx").is_file())
    return ModelInfo(available=available, architecture=metadata.get("model_name", metadata.get("architecture", "MobileNetV2")), input_size=metadata.get("input_shape", metadata.get("input_size", [224,224,3])), classes=app.state.classes, version=MODEL_VERSION, metadata=metadata)

@app.get("/models", tags=["model"])
@app.get("/api/models", tags=["model"])
def models():
    if INFERENCE_RUNTIME == "onnx":
        return {"models": [{"id": DEFAULT_MODEL_ID, **MODEL_ARTIFACTS[DEFAULT_MODEL_ID], "available": (MODEL_DIR / "pneumonia_inference.onnx").is_file()}]}
    return {"models": [{"id": model_id, **artifact, "available": (MODEL_DIR / artifact["file"]).is_file()} for model_id, artifact in MODEL_ARTIFACTS.items()]}

@app.get("/metrics", tags=["model"])
@app.get("/api/metrics", tags=["model"])
def metrics(disease_type: str = Query("pneumonia")):
    if disease_type == "mri":
        path = MODEL_DIR.parent / "mri" / "deployment_config.json"
        if not path.is_file(): return {"available": False, "message": "MRI evaluation configuration is unavailable."}
        config = json.loads(path.read_text(encoding="utf-8"))
        return {"available": True, "disease_type": "mri", "source": "saved deployment evaluation config",
                "accuracy": config.get("benchmark_accuracy"), "training_accuracy": config.get("training_accuracy"),
                "best_epoch": config.get("best_epoch"),
                "validation_accuracy": config.get("validation_accuracy"), "precision": config.get("precision_macro"),
                "recall": config.get("recall_macro"), "f1": config.get("f1_macro"),
                "roc_auc": config.get("roc_auc_macro"), "test_images": config.get("testing_images"),
                "missed_tumours": config.get("missed_tumours"), "false_tumour_alerts": config.get("false_tumour_alerts"),
                "external_generalization_verified": config.get("external_generalization_verified", False),
                "clinical_validation": config.get("clinical_validation", False), "review_required": True}
    if disease_type != "pneumonia": raise HTTPException(422, "disease_type must be 'pneumonia' or 'mri'.")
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

@app.get("/classes", tags=["model"])
def classes_endpoint():
    from predict import load_model_config
    pneumonia = load_model_config().get("classes", {"0": "NORMAL", "1": "PNEUMONIA"})
    mri = {}
    try:
        config_path = MODEL_DIR.parent / "mri" / "deployment_config.json"
        if config_path.is_file(): mri = json.loads(config_path.read_text(encoding="utf-8")).get("class_names", [])
    except (OSError, ValueError):
        pass
    return {"pneumonia": list(pneumonia.values()), "mri": mri}

async def read_upload(file: UploadFile):
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES / (1024 * 1024)
        raise HTTPException(413, {"code": "FILE_TOO_LARGE", "message": f"Image exceeds the {limit_mb:g} MB upload limit."})
    try:
        return open_image(data)
    except ImageTooLarge as exc:
        raise HTTPException(413, {"code": "IMAGE_TOO_LARGE", "message": str(exc)}) from exc
    except InvalidImage as exc:
        raise HTTPException(400, {"code": exc.code, "message": str(exc)}) from exc

def require_validated_modality(image, disease_type):
    aliases = {"mri": "mri", "brain_mri": "mri", "pneumonia": "pneumonia", "chest_xray": "pneumonia"}
    selected = aliases.get(str(disease_type).strip().lower())
    if selected is None:
        raise HTTPException(422, {"status": "not_analyzable", "code": "INVALID_TEST_TYPE", "message": "Select MRI or Pneumonia test."})
    try:
        result = validate_modality(image)
    except ValidatorUnavailable as exc:
        logger.error("Medical image validator unavailable: %s", exc)
        raise HTTPException(503, {"status": "unavailable", "code": "VALIDATION_SERVICE_UNAVAILABLE", "message": VALIDATOR_UNAVAILABLE_MESSAGE}) from exc
    detected = result["detected_modality"]
    if detected == "unsupported_image":
        raise HTTPException(422, {"status": "not_analyzable", "code": "UNSUPPORTED_IMAGE", "message": UNSUPPORTED_IMAGE_MESSAGE})
    if not result["accepted"] or detected not in MODALITY_TESTS:
        raise HTTPException(422, {"status": "not_analyzable", "code": "UNCERTAIN_MODALITY", "message": UNCERTAIN_IMAGE_MESSAGE})
    suggested, message = MODALITY_TESTS[detected]
    if suggested != selected:
        raise HTTPException(422, {"status": "not_analyzable", "code": "MODALITY_MISMATCH", "selected_test": selected, "detected_modality": detected, "suggested_test": suggested, "message": message})

def run_inference(image, opacity=0.45, model_id=DEFAULT_MODEL_ID, disease_type="pneumonia", include_gradcam=True):
    global _INFERENCE_ACTIVE, _INFERENCE_WAITING
    with _INFERENCE_QUEUE:
        queued = _INFERENCE_ACTIVE
        if queued:
            if _INFERENCE_WAITING >= _MAX_QUEUED_INFERENCES:
                memory_snapshot("inference_rejected_queue_full", disease_type=disease_type)
                raise HTTPException(503, "The analysis queue is full. Please retry in a moment.", headers={"Retry-After": "5"})
            _INFERENCE_WAITING += 1
            deadline = time.monotonic() + _INFERENCE_QUEUE_TIMEOUT_SECONDS
            try:
                while _INFERENCE_ACTIVE:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        memory_snapshot("inference_rejected_queue_timeout", disease_type=disease_type)
                        raise HTTPException(503, "Your analysis waited too long. Please retry.", headers={"Retry-After": "5"})
                    _INFERENCE_QUEUE.wait(remaining)
            finally:
                _INFERENCE_WAITING -= 1
        _INFERENCE_ACTIVE = True
    try:
        memory_snapshot("inference_start", disease_type=disease_type, gradcam=include_gradcam)
        result = _run_inference(image, opacity, model_id, disease_type, include_gradcam)
        memory_snapshot("inference_complete", disease_type=disease_type, gradcam=include_gradcam)
        return result
    finally:
        with _INFERENCE_QUEUE:
            _INFERENCE_ACTIVE = False
            _INFERENCE_QUEUE.notify(1)

def _run_inference(image, opacity, model_id, disease_type, include_gradcam):
    if INFERENCE_RUNTIME == "onnx":
        if disease_type not in {"mri", "pneumonia"}:
            raise HTTPException(422, "disease_type must be 'pneumonia' or 'mri'.")
        if disease_type == "pneumonia" and model_id != DEFAULT_MODEL_ID:
            raise HTTPException(422, "Production ONNX runtime currently supports the default MobileNetV2 model only.")
        try:
            from onnx_runtime import infer_mri as onnx_mri, infer_pneumonia as onnx_pneumonia
            start = time.perf_counter()
            result = onnx_mri(image, opacity, include_gradcam) if disease_type == "mri" else onnx_pneumonia(image, opacity, include_gradcam)
            explanation = ("Positive model activation only; the overlay is not a validated tumour segmentation."
                           if disease_type == "mri" else
                           "Grad-CAM highlights model attention, not confirmed disease locations." if include_gradcam
                           else "Grad-CAM was not requested.")
            return PredictionResponse(status="success", disease_type=disease_type, prediction=result["prediction"],
                confidence=result["confidence"], probabilities=result["probabilities"], model=result["model"],
                heatmap=result["heatmap"], overlay=result["overlay"], processed_image=result.get("processed_image"),
                processing_time_ms=round((time.perf_counter()-start)*1000, 2), disclaimer=DISCLAIMER,
                explanation=explanation, gradcam_available=result["gradcam_available"],
                explanation_method=result.get("explanation_method", "Grad-CAM" if include_gradcam else None),
                review_required=True, clinical_validation=False, recommendation=RECOMMENDATION)
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("ONNX %s inference failed", disease_type)
            raise HTTPException(503, f"{disease_type.upper()} model is unavailable or could not run.") from exc
    if disease_type == "mri":
        try:
            from mri_runtime import infer_mri
            start = time.perf_counter()
            result = infer_mri(image, opacity, include_gradcam)
            return PredictionResponse(status="success", disease_type="mri", prediction=result["prediction"], confidence=result["confidence"], probabilities=result["probabilities"], model=result["model"], heatmap=result["heatmap"], overlay=result["overlay"], processed_image=result["processed_image"], processing_time_ms=round((time.perf_counter()-start)*1000, 2), disclaimer=DISCLAIMER, explanation="Positive model activation only; the overlay is not a validated tumour segmentation." if result["gradcam_available"] else "No positive Grad-CAM activation was available.", gradcam_available=result["gradcam_available"], explanation_method=result["explanation_method"], review_required=True, clinical_validation=False, recommendation=RECOMMENDATION)
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("MRI inference failed")
            raise HTTPException(503, "MRI model is unavailable or could not run.") from exc
    if disease_type != "pneumonia":
        raise HTTPException(422, "disease_type must be 'pneumonia' or 'mri'.")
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
        return _predict_with_model(model, classes, metadata, image, opacity, include_gradcam)

def _predict_with_model(model, classes, metadata, image, opacity, include_gradcam=True):
    start = time.perf_counter()
    tensor = preprocess_image(image, metadata)
    pneumonia = predict_probability(model, tensor)
    probabilities = {"NORMAL": 1.0-pneumonia, "PNEUMONIA": pneumonia}
    threshold = float(metadata.get("classification_threshold", 0.5))
    prediction = "PNEUMONIA" if pneumonia >= threshold else "NORMAL"
    result = explain(model, tensor, image, opacity=opacity) if include_gradcam else {"heatmap": None, "overlay": None}
    model_name = metadata.get("model_label", metadata.get("model_name", "MobileNetV2"))
    return PredictionResponse(status="success", disease_type="pneumonia", prediction=prediction, confidence=probabilities[prediction], probabilities=probabilities, model=model_name, heatmap=result["heatmap"], overlay=result["overlay"], processing_time_ms=round((time.perf_counter()-start)*1000, 2), disclaimer=DISCLAIMER, explanation="Grad-CAM highlights regions that influenced the model. Highlighted areas are model attention, not confirmed disease locations." if include_gradcam else "Grad-CAM was not requested.", gradcam_available=result["heatmap"] is not None, explanation_method="Grad-CAM" if result["heatmap"] is not None else None, recommendation=RECOMMENDATION)

@app.post("/predict", response_model=PredictionResponse, tags=["prediction"])
@app.post("/api/predict", response_model=PredictionResponse, tags=["prediction"])
async def predict(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1), model: str = Form(DEFAULT_MODEL_ID), disease_type: str = Form("pneumonia"), include_gradcam: bool = Form(True)):
    image = await read_upload(file)
    await run_in_threadpool(require_validated_modality, image, disease_type)
    try: return await run_in_threadpool(run_inference, image, opacity, model, disease_type.lower(), include_gradcam)
    except HTTPException: raise
    except Exception as exc:
        logger.exception("Inference failed")
        raise HTTPException(500, "Image inference failed.") from exc

@app.post("/api/explain", tags=["prediction"])
async def explain_image(file: UploadFile = File(...), opacity: float = Form(0.45, ge=0, le=1), model: str = Form(DEFAULT_MODEL_ID), disease_type: str = Form("pneumonia")):
    image = await read_upload(file)
    await run_in_threadpool(require_validated_modality, image, disease_type)
    result = await run_in_threadpool(run_inference, image, opacity, model, disease_type.lower(), True)
    return {"status": result.status, "disease_type": result.disease_type, "prediction": result.prediction,
            "heatmap": result.heatmap, "overlay": result.overlay, "gradcam_available": result.gradcam_available,
            "explanation_method": result.explanation_method, "explanation": result.explanation}
