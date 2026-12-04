from typing import Any
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_available: bool = False
    model_version: str
    validation_available: bool = False
    process_rss_bytes: int | None = None
    cgroup_memory_bytes: int | None = None

class PredictionResponse(BaseModel):
    status: str
    prediction: str
    confidence: float
    probabilities: dict[str, float]
    model: str
    heatmap: str | None
    overlay: str | None
    processing_time_ms: float
    disclaimer: str
    explanation: str
    disease_type: str = "pneumonia"
    gradcam_available: bool = True
    explanation_method: str | None = "Grad-CAM"
    review_required: bool = True
    clinical_validation: bool = False
    processed_image: str | None = None
    recommendation: str = "Share this research result and the original scan with a qualified clinician. Do not use the model output alone to make diagnosis or treatment decisions."

class ModelInfo(BaseModel):
    available: bool
    architecture: str
    input_size: list[int]
    classes: list[str]
    version: str
    metadata: dict[str, Any] = {}
