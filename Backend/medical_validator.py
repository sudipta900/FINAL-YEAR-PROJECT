"""Fail-closed shared modality gate backed by the exported ONNX validator."""
import hashlib
import json
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from config import VALIDATOR_DIR

MODEL_PATH = VALIDATOR_DIR / "medical_validator.onnx"
CONFIG_PATH = VALIDATOR_DIR / "validator_calibration.json"
CHECKSUM_PATH = VALIDATOR_DIR / "sha256.json"
_LOCK = threading.Lock()
_SESSION = None
_CONFIG = None
CLASSES = ["brain_mri", "chest_xray", "unsupported_image"]
IMAGE_SIZE = 160


class ValidatorUnavailable(RuntimeError):
    pass


def is_available():
    try:
        _load()
        return True
    except ValidatorUnavailable:
        return False


def _load():
    global _SESSION, _CONFIG
    if _SESSION is not None:
        return _SESSION, _CONFIG
    with _LOCK:
        if _SESSION is not None:
            return _SESSION, _CONFIG
        try:
            for artifact in (MODEL_PATH, CONFIG_PATH, CHECKSUM_PATH):
                if not artifact.is_file():
                    raise ValueError(f"Missing validator artifact: {artifact.name}")
            checksums = json.loads(CHECKSUM_PATH.read_text(encoding="utf-8"))
            for artifact in (MODEL_PATH, CONFIG_PATH):
                expected = checksums.get(artifact.name, "").lower()
                if len(expected) != 64 or hashlib.sha256(artifact.read_bytes()).hexdigest() != expected:
                    raise ValueError(f"SHA-256 verification failed: {artifact.name}")

            config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if (config.get("schema_version") != "standalone-v1"
                    or config.get("class_names") != CLASSES
                    or config.get("input") != {
                        "name": "image", "layout": "NHWC", "dtype": "float32",
                        "size": [160, 160], "color": "RGB", "range": [0, 255],
                        "resize": "pillow_bilinear", "exif_transpose": True,
                    }
                    or config.get("distance") != "cosine_distance_l2_normalized"):
                raise ValueError("Unexpected validator calibration schema")
            thresholds = config["thresholds"]
            for name in CLASSES[:2]:
                item = thresholds[name]
                centroid = np.asarray(item["centroid"], dtype=np.float64)
                if (centroid.shape != (576,) or not np.isfinite(centroid).all()
                        or not np.isfinite([item["min_probability"], item["max_cosine_distance"]]).all()
                        or not 0 <= item["min_probability"] <= 1
                        or item["max_cosine_distance"] <= 0):
                    raise ValueError(f"Invalid calibration data for {name}")

            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = opts.inter_op_num_threads = 1
            opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
            opts.enable_mem_pattern = False
            opts.enable_cpu_mem_arena = False
            session = ort.InferenceSession(str(MODEL_PATH), sess_options=opts, providers=["CPUExecutionProvider"])
            input_meta = session.get_inputs()
            outputs = session.get_outputs()
            if (len(input_meta) != 1 or len(outputs) != 2
                    or input_meta[0].name != config["input"]["name"]
                    or input_meta[0].type != "tensor(float)"
                    or input_meta[0].shape[1:] != [160, 160, 3]):
                raise ValueError("ONNX input does not match exported schema")
            output_map = {item.name: item for item in outputs}
            names = config["outputs"]
            if set(names) != {"probabilities", "embedding"} or any(name not in output_map for name in names.values()):
                raise ValueError("ONNX output names do not match calibration")
            if (output_map[names["probabilities"]].shape[1:] != [3]
                    or output_map[names["embedding"]].shape[1:] != [576]
                    or any(output_map[n].type != "tensor(float)" for n in names.values())):
                raise ValueError("ONNX output shapes do not match class ordering and embedding")
            config["_output_names"] = [names["probabilities"], names["embedding"]]
            config["_input_name"] = input_meta[0].name
            _SESSION, _CONFIG = session, config
            return _SESSION, _CONFIG
        except Exception as exc:
            raise ValidatorUnavailable("Validator artifacts are missing, invalid, or incompatible") from exc


def validate_modality(image):
    session, config = _load()
    prepared = ImageOps.exif_transpose(image).convert("RGB").resize(
        (IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.BILINEAR)
    # The exported graph performs its own learned model preprocessing. Supply raw RGB [0,255].
    tensor = np.asarray(prepared, dtype=np.float32)[None, ...]
    try:
        probabilities, embedding = session.run(config["_output_names"], {config["_input_name"]: tensor})
    except Exception as exc:
        raise ValidatorUnavailable("Validator inference failed") from exc
    p = np.asarray(probabilities[0], dtype=np.float64)
    vector = np.asarray(embedding[0], dtype=np.float64)
    if (p.shape != (3,) or vector.shape != (576,) or not np.isfinite(p).all()
            or not np.isfinite(vector).all() or np.any(p < 0) or np.any(p > 1)
            or not np.isclose(p.sum(), 1.0, atol=1e-3)):
        raise ValidatorUnavailable("Validator returned invalid output")
    detected = CLASSES[int(np.argmax(p))]
    confidence = float(p.max())
    common = {
        "detected_modality": detected,
        "confidence": confidence,
        "probabilities": {name: float(p[index]) for index, name in enumerate(CLASSES)},
    }
    if detected == "unsupported_image":
        return {"accepted": False, **common, "distance": None, "rejection_reason": "unsupported_class"}
    norm = float(np.linalg.norm(vector))
    if norm <= 1e-12:
        return {"accepted": False, **common, "distance": None, "rejection_reason": "zero_embedding_norm"}
    vector /= norm
    stats = config["thresholds"][detected]
    centroid = np.asarray(stats["centroid"], dtype=np.float64)
    centroid_norm = float(np.linalg.norm(centroid))
    if centroid_norm <= 1e-12:
        raise ValidatorUnavailable("Invalid calibration centroid")
    centroid /= centroid_norm
    # Calibration uses cosine distance on L2-normalized vectors: 1 - dot(u, c).
    # The Euclidean chord distance is sqrt(2 * cosine_distance), so comparing it
    # directly with the exported cosine threshold would reject valid images.
    cosine_similarity = float(np.dot(vector, centroid))
    distance = max(0.0, min(2.0, 1.0 - cosine_similarity))
    probability_pass = confidence >= stats["min_probability"]
    distance_pass = distance <= stats["max_cosine_distance"]
    accepted = probability_pass and distance_pass
    reasons = []
    if not probability_pass:
        reasons.append("below_probability_threshold")
    if not distance_pass:
        reasons.append("beyond_max_cosine_distance")
    return {
        "accepted": accepted, **common, "distance": distance,
        "max_cosine_distance": float(stats["max_cosine_distance"]),
        "min_probability": float(stats["min_probability"]),
        "probability_pass": probability_pass, "distance_pass": distance_pass,
        "rejection_reason": ",".join(reasons) if reasons else None,
    }
