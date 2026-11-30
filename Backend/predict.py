"""Model lifecycle and prediction helpers."""
import json
from config import DEFAULT_MODEL_ID, MODEL_ARTIFACTS, MODEL_CONFIG_PATH, MODEL_DIR, MODEL_PATH

def load_model_config():
    if not MODEL_CONFIG_PATH.is_file():
        return {}
    return json.loads(MODEL_CONFIG_PATH.read_text(encoding="utf-8"))

def load_artifacts(model_id=DEFAULT_MODEL_ID):
    artifact = MODEL_ARTIFACTS.get(model_id)
    if artifact is None:
        raise ValueError(f"Unknown model selection: {model_id}")
    path = MODEL_PATH if model_id == DEFAULT_MODEL_ID else MODEL_DIR / artifact["file"]
    if not path.is_file():
        raise FileNotFoundError(f"Model artifact is missing: {path}")
    import tensorflow as tf
    model = tf.keras.models.load_model(path, compile=False)
    config = load_model_config() if model_id == DEFAULT_MODEL_ID else {}
    configured_classes = config.get("classes", {})
    classes = [configured_classes[str(i)] for i in range(len(configured_classes))] if configured_classes else ["NORMAL", "PNEUMONIA"]
    metadata = {**config, "model_name": artifact["name"], "model_label": artifact["label"], "artifact": artifact["file"], "classification_threshold": config.get("classification_threshold", 0.5)}
    if classes != ["NORMAL", "PNEUMONIA"]:
        raise ValueError("class_names.json must map sigmoid 0 to NORMAL and 1 to PNEUMONIA")
    return model, classes, metadata

def predict_probability(model, tensor):
    return float(model.predict(tensor, verbose=0).reshape(-1)[0])
