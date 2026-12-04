"""CPU-only ONNX inference for the production pneumonia and MRI models."""
import base64
import json
import threading
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from config import BASE_DIR
from gradcam import render_cam

MODEL_DIR = BASE_DIR / "models"
_LOCK = threading.Lock()
_SESSIONS = None


def load_sessions(disease_type=None):
    global _SESSIONS
    if _SESSIONS is not None:
        if disease_type is None or disease_type in _SESSIONS:
            return _SESSIONS
    with _LOCK:
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.enable_mem_pattern = False
        options.enable_cpu_mem_arena = False
        if _SESSIONS is None:
            pneumonia_meta = json.loads((MODEL_DIR / "pneumonia" / "Pneumonia_Model_Config.json").read_text(encoding="utf-8"))
            pneumonia_cam = json.loads((MODEL_DIR / "pneumonia" / "pneumonia_gradcam_config.json").read_text(encoding="utf-8"))
            mri_meta = json.loads((MODEL_DIR / "mri" / "deployment_config.json").read_text(encoding="utf-8"))
            _SESSIONS = {"pneumonia_meta": pneumonia_meta, "pneumonia_cam": pneumonia_cam, "mri_meta": mri_meta}
        if disease_type in {"pneumonia", "mri"}:
            selected = disease_type
            for previous in ("pneumonia", "mri"):
                if previous != selected:
                    _SESSIONS.pop(previous, None)
            if selected not in _SESSIONS:
                path = MODEL_DIR / selected / ("pneumonia_inference.onnx" if selected == "pneumonia" else "mri_inference.onnx")
                _SESSIONS[selected] = ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
    return _SESSIONS


def has_loaded_model():
    return _SESSIONS is not None and any(name in _SESSIONS for name in ("pneumonia", "mri"))


def _encoded_jpeg(image):
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def infer_pneumonia(image, opacity=0.45, include_gradcam=True):
    items = load_sessions("pneumonia")
    meta, cam_meta = items["pneumonia_meta"], items["pneumonia_cam"]
    prepared = ImageOps.exif_transpose(image).convert("RGB")
    shape = meta.get("input_shape", [224, 224, 3])
    # The ONNX graph was verified against the source Keras model with this
    # explicit input contract. Fail closed if the exported sidecar is absent
    # or incompatible, rather than silently feeding pixels at the wrong scale.
    input_preprocessing = cam_meta.get("onnx_input_preprocessing")
    expected = {
        "method": "mobilenet_v2_preprocess_input",
        "resize_interpolation": "bilinear",
        "input_pixel_range": [0, 255],
        "output_pixel_range": [-1, 1],
    }
    if not isinstance(input_preprocessing, dict) or any(input_preprocessing.get(k) != v for k, v in expected.items()):
        raise RuntimeError("Pneumonia ONNX preprocessing metadata is missing or invalid.")
    scale, offset = float(input_preprocessing.get("scale", 0)), float(input_preprocessing.get("offset", 0))
    if not np.isclose(scale, 1.0 / 127.5) or not np.isclose(offset, -1.0):
        raise RuntimeError("Pneumonia ONNX preprocessing scale is missing or invalid.")
    prepared = prepared.resize((int(shape[1]), int(shape[0])), Image.Resampling.BILINEAR)
    pixels = np.asarray(prepared, dtype=np.float32)
    tensor = np.expand_dims(pixels * scale + offset, 0)
    names = [x.name for x in items["pneumonia"].get_outputs()]
    conv_name = next(x for x in names if "last_conv_activation" in x.lower())
    score_name = next(x for x in names if "probability" in x.lower())
    activation, score_array = items["pneumonia"].run([conv_name, score_name], {"image": tensor})
    score = float(score_array[0, 0])
    threshold = float(cam_meta.get("classification_threshold", 0.5))
    positive = score >= threshold
    classes = meta.get("classes", {"0": "NORMAL", "1": "PNEUMONIA"})
    class_names = [classes[str(i)] for i in range(2)]
    prediction = class_names[1 if positive else 0]
    explanation = {"heatmap": None, "overlay": None}
    if include_gradcam:
        pre = activation * np.asarray(cam_meta["batch_norm_scale"], np.float32)[None, None, None, :] + np.asarray(cam_meta["batch_norm_offset"], np.float32)[None, None, None, :]
        derivative_mask = ((pre > 0) & (pre < float(cam_meta["post_activation_max"]))).astype(np.float32)
        gradient = (1.0 if positive else -1.0) * np.asarray(cam_meta["dense_sigmoid_kernel"], np.float32)[None, None, None, :] * np.asarray(cam_meta["batch_norm_scale"], np.float32)[None, None, None, :] * derivative_mask
        weights = gradient.mean(axis=(1, 2), keepdims=True)
        cam = np.maximum((activation * weights).sum(axis=-1)[0], 0)
        explanation = render_cam(cam, prepared, opacity)
    return {"prediction": prediction, "confidence": score if positive else 1-score,
            "probabilities": {class_names[0]: 1-score, class_names[1]: score},
            "model": cam_meta.get("model_name", "MobileNetV2"), "heatmap": explanation["heatmap"],
            "overlay": explanation["overlay"], "gradcam_available": explanation["heatmap"] is not None,
            "processed_image": _encoded_jpeg(prepared)}


def _prepare_mri(image, config):
    size = int(config["image_size"])
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = ImageOps.pad(image, (size, size), method=Image.Resampling.BILINEAR,
                         color=tuple(config.get("padding_color", [0, 0, 0])))
    array = np.asarray(image, dtype=np.float32) / 255.0
    mean = np.asarray(config["normalization_mean"], dtype=np.float32)
    std = np.asarray(config["normalization_std"], dtype=np.float32)
    tensor = ((array - mean) / std).transpose(2, 0, 1)[None].copy()
    return image, tensor


def infer_mri(image, opacity=0.45, include_gradcam=True):
    items = load_sessions("mri")
    config, session = items["mri_meta"], items["mri"]
    prepared, tensor = _prepare_mri(image, config)
    names = [x.name for x in session.get_outputs()]
    requested = ["logits"]
    if include_gradcam:
        requested = ["last_conv_activation", "logits", "head_gradient"]
    outputs = dict(zip(requested, session.run(requested, {"image": tensor})))
    logits = outputs["logits"][0]
    shifted = logits - np.max(logits)
    probability = np.exp(shifted) / np.exp(shifted).sum()
    index = int(np.argmax(probability))
    explanation = {"heatmap": None, "overlay": None}
    if include_gradcam:
        activation = outputs["last_conv_activation"][0]
        gradient = outputs["head_gradient"][0, index] / 196.0
        cam = np.maximum((activation * gradient[:, None, None]).sum(axis=0), 0)
        explanation = render_cam(cam, prepared, opacity)
    classes = config["class_names"]
    return {"prediction": classes[index], "confidence": float(probability[index]),
            "probabilities": {name: float(probability[i]) for i, name in enumerate(classes)},
            "model": config["model_name"], "heatmap": explanation["heatmap"],
            "overlay": explanation["overlay"], "processed_image": _encoded_jpeg(prepared),
            "gradcam_available": explanation["heatmap"] is not None,
            "explanation_method": "Grad-CAM on the final convolutional activations before max-pooling"}
