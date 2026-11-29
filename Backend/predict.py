"""Model lifecycle and prediction helpers."""
import json
from config import MODEL_PATH, CLASS_NAMES_PATH, METADATA_PATH

def load_artifacts():
    if not MODEL_PATH.is_file():
        return None, ["NORMAL", "PNEUMONIA"], {}
    import tensorflow as tf
    model = tf.keras.models.load_model(MODEL_PATH, compile=False)
    classes = json.loads(CLASS_NAMES_PATH.read_text()) if CLASS_NAMES_PATH.exists() else ["NORMAL", "PNEUMONIA"]
    metadata = json.loads(METADATA_PATH.read_text()) if METADATA_PATH.exists() else {}
    if classes != ["NORMAL", "PNEUMONIA"]:
        raise ValueError("class_names.json must map sigmoid 0 to NORMAL and 1 to PNEUMONIA")
    return model, classes, metadata

def predict_probability(model, tensor):
    return float(model.predict(tensor, verbose=0).reshape(-1)[0])
