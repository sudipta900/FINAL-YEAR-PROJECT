from typing import Any
from pydantic import BaseModel

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str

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

class ModelInfo(BaseModel):
    available: bool
    architecture: str
    input_size: list[int]
    classes: list[str]
    version: str
    metadata: dict[str, Any] = {}
