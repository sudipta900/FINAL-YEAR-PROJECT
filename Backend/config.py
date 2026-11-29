"""Runtime configuration for Lumina XAI."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "models" / "lumina_model.keras"))
CLASS_NAMES_PATH = BASE_DIR / "models" / "class_names.json"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
IMAGE_SIZE = (224, 224)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_ORIGINS = [x.strip() for x in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,https://final-year-project-x402.onrender.com").split(",") if x.strip()]
MODEL_VERSION = os.getenv("MODEL_VERSION", "untrained")
