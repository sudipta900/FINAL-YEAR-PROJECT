"""Model lifecycle and prediction helpers."""
import json
import tempfile
import zipfile
from pathlib import Path
from config import DEFAULT_MODEL_ID, MODEL_ARTIFACTS, MODEL_CONFIG_PATH, MODEL_DIR, MODEL_PATH
from memory_monitor import snapshot as memory_snapshot


def _strip_empty_quantization_config(value):
    changed = False
    if isinstance(value, dict):
        if value.get("quantization_config", object()) is None:
            value.pop("quantization_config")
            changed = True
        for child in value.values():
            changed = _strip_empty_quantization_config(child) or changed
    elif isinstance(value, list):
        for child in value:
            changed = _strip_empty_quantization_config(child) or changed
    return changed


def _load_model_compatibly(path, load_model):
    if path.suffix.lower() != ".keras":
        return load_model(path, compile=False)

    with zipfile.ZipFile(path) as archive:
        config = json.loads(archive.read("config.json"))
        if not _strip_empty_quantization_config(config):
            return load_model(path, compile=False)

        with tempfile.TemporaryDirectory(prefix="lumina-model-") as directory:
            compatible_path = Path(directory) / path.name
            with zipfile.ZipFile(compatible_path, "w") as compatible_archive:
                for entry in archive.infolist():
                    data = (
                        json.dumps(config, separators=(",", ":")).encode("utf-8")
                        if entry.filename == "config.json"
                        else archive.read(entry.filename)
                    )
                    compatible_archive.writestr(entry, data)
            return load_model(compatible_path, compile=False)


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
    memory_snapshot("tensorflow_runtime_imported", model=model_id)
    model = _load_model_compatibly(path, tf.keras.models.load_model)
    memory_snapshot("pneumonia_model_initialized", model=model_id)
    config = load_model_config() if model_id == DEFAULT_MODEL_ID else {}
    configured_classes = config.get("classes", {})
    classes = [configured_classes[str(i)] for i in range(len(configured_classes))] if configured_classes else ["NORMAL", "PNEUMONIA"]
    metadata = {**config, "model_name": artifact["name"], "model_label": artifact["label"], "artifact": artifact["file"], "classification_threshold": config.get("classification_threshold", 0.5)}
    if classes != ["NORMAL", "PNEUMONIA"]:
        raise ValueError("class_names.json must map sigmoid 0 to NORMAL and 1 to PNEUMONIA")
    return model, classes, metadata

def predict_probability(model, tensor):
    return float(model.predict(tensor, verbose=0).reshape(-1)[0])
