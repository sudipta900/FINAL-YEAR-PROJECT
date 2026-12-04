"""Runtime configuration for Lumina XAI."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


def _configured_path(name, default):
    value = os.getenv(name)
    path = Path(value) if value else default
    return path if path.is_absolute() else BASE_DIR / path


MODEL_DIR = _configured_path("MODEL_DIR", BASE_DIR / "models" / "pneumonia")
VALIDATOR_DIR = _configured_path("VALIDATOR_DIR", BASE_DIR / "medical_validator")
MODEL_CONFIG_PATH = _configured_path("MODEL_CONFIG_PATH", MODEL_DIR / "Pneumonia_Model_Config.json")
DEFAULT_MODEL_ID = "mobilenetv2_98"
MODEL_ARTIFACTS = {
    "mobilenetv2_98": {"file": "MobileNetV2_Accuracy_98.keras", "name": "MobileNetV2", "label": "MobileNetV2 (98% accuracy)"},
    "mobilenetv2_97": {"file": "MobileNetV2_Accuracy_97.46.keras", "name": "MobileNetV2", "label": "MobileNetV2 (97.46% accuracy)"},
    "densenet121": {"file": "DenseNet121_Pneumonia.keras", "name": "DenseNet121", "label": "DenseNet121"},
    "efficientnetb0": {"file": "EfficientNetB0_Pneumonia.keras", "name": "EfficientNetB0", "label": "EfficientNetB0"},
}
MODEL_PATH = _configured_path("MODEL_PATH", MODEL_DIR / MODEL_ARTIFACTS[DEFAULT_MODEL_ID]["file"])
CLASS_NAMES_PATH = BASE_DIR / "models" / "class_names.json"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
IMAGE_SIZE = (224, 224)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MIN_IMAGE_WIDTH = int(os.getenv("MIN_IMAGE_WIDTH", "128"))
MIN_IMAGE_HEIGHT = int(os.getenv("MIN_IMAGE_HEIGHT", "128"))
if not 1 <= MIN_IMAGE_WIDTH <= 4096 or not 1 <= MIN_IMAGE_HEIGHT <= 4096:
    raise ValueError("MIN_IMAGE_WIDTH and MIN_IMAGE_HEIGHT must be between 1 and 4096.")
ALLOWED_ORIGINS = [x.strip() for x in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173,https://final-year-project-x402.onrender.com").split(",") if x.strip()]
MODEL_VERSION = os.getenv("MODEL_VERSION", "1.0.0")
INFERENCE_RUNTIME = os.getenv("INFERENCE_RUNTIME", "legacy").strip().lower()
