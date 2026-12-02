"""Lazy CPU runtime for the exported four-class MRI checkpoint."""
import json
import base64
import importlib
import os
import sys
from io import BytesIO
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from memory_monitor import snapshot as memory_snapshot

BASE_DIR = Path(__file__).resolve().parent
MRI_DIR = BASE_DIR / "models" / "mri"
MRI_CHECKPOINT = MRI_DIR / "MRI_VGG16_Final.pth"
MRI_CONFIG = MRI_DIR / "deployment_config.json"
_LOCK = threading.Lock()
_MODEL = None
_CONFIG = None


def _import_torch():
    try:
        return importlib.import_module("torch")
    except ModuleNotFoundError as exc:
        if exc.name != "torch":
            raise
        package_dir = os.getenv("MRI_TORCH_SITE_PACKAGES", "").strip()
        if not package_dir or not Path(package_dir, "torch", "__init__.py").is_file():
            raise RuntimeError(
                "PyTorch is missing from this backend Python. Set MRI_TORCH_SITE_PACKAGES "
                "to the site-packages directory of the existing MRI model environment."
            ) from exc
        sys.path.insert(0, package_dir)
        return importlib.import_module("torch")


def load_mri_model():
    global _MODEL, _CONFIG
    if _MODEL is not None:
        return _MODEL, _CONFIG
    with _LOCK:
        if _MODEL is not None:
            return _MODEL, _CONFIG
        if not MRI_CHECKPOINT.is_file() or not MRI_CONFIG.is_file():
            raise FileNotFoundError("MRI model artifacts are missing.")
        torch = _import_torch()
        from torch import nn
        memory_snapshot("pytorch_runtime_imported", model="mri")

        config = json.loads(MRI_CONFIG.read_text(encoding="utf-8"))
        size = int(config["image_size"])
        if size != 224 or config.get("architecture") != "VGG16HighResolution":
            raise ValueError("Unsupported MRI deployment architecture or input size.")

        class VGG16HighResolution(nn.Module):
            def __init__(self):
                super().__init__()
                layers, channels = [], 3
                for item in (64, 64, "M", 128, 128, "M", 256, 256, 256, "M",
                             512, 512, 512, "M", 512, 512, 512, "M"):
                    if item == "M":
                        layers.append(nn.MaxPool2d(2, 2))
                    else:
                        layers.extend((nn.Conv2d(channels, item, 3, padding=1), nn.ReLU(inplace=True)))
                        channels = item
                self.features = nn.Sequential(*layers)
                self.pool = nn.AdaptiveAvgPool2d((1, 1))
                self.head = nn.Sequential(nn.Flatten(), nn.Linear(512, 256), nn.ReLU(),
                                          nn.Dropout(float(config["classification_head"]["dropout"])),
                                          nn.Linear(256, int(config["num_classes"])))

            def forward(self, x):
                return self.head(self.pool(self.features(x)))

        model = VGG16HighResolution()
        state = torch.load(MRI_CHECKPOINT, map_location="cpu", weights_only=True)
        model.load_state_dict(state, strict=True)
        model.eval()
        memory_snapshot("mri_model_initialized", parameters=sum(parameter.numel() for parameter in model.parameters()))
        _CONFIG, _MODEL = config, model
        return _MODEL, _CONFIG


def prepare_mri_image(image, config):
    """Apply EXIF correction, RGB conversion, aspect padding and ImageNet norm."""
    torch = _import_torch()

    size = int(config["image_size"])
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = ImageOps.pad(image, (size, size), method=Image.Resampling.BILINEAR,
                         color=tuple(config.get("padding_color", [0, 0, 0])))
    array = np.asarray(image, dtype=np.float32) / 255.0
    mean = np.asarray(config["normalization_mean"], dtype=np.float32)
    std = np.asarray(config["normalization_std"], dtype=np.float32)
    tensor = torch.from_numpy(((array - mean) / std).transpose(2, 0, 1).copy()).unsqueeze(0)
    return image, tensor


def infer_mri(image, opacity=0.45, include_gradcam=True):
    torch = _import_torch()
    from gradcam import render_cam

    model, config = load_mri_model()
    memory_snapshot("mri_inference_start", gradcam=include_gradcam)
    prepared, tensor = prepare_mri_image(image, config)
    classes = config["class_names"]
    torch.set_num_threads(1)
    if include_gradcam:
        # Explain the last convolutional activation before the final max pool.
        activation = model.features[:30](tensor).detach().requires_grad_(True)
        logits = model.head(model.pool(model.features[30:](activation)))
        index = int(logits.detach().argmax(1).item())
        gradient = torch.autograd.grad(logits[0, index], activation)[0]
        cam = (gradient.mean((2, 3), keepdim=True) * activation).sum(1).relu()[0]
        logits = logits.detach()
    else:
        with torch.inference_mode():
            logits = model(tensor)
        index = int(logits.argmax(1).item())
        cam = None
    probabilities = torch.softmax(logits[0], dim=0).cpu().numpy()
    memory_snapshot("mri_gradcam_complete" if include_gradcam else "mri_inference_complete", gradcam=include_gradcam)
    explanation = render_cam(cam, prepared, opacity) if cam is not None else {"heatmap": None, "overlay": None}
    processed_buffer = BytesIO()
    prepared.save(processed_buffer, format="JPEG", quality=90)
    return {
        "prediction": classes[index], "confidence": float(probabilities[index]),
        "probabilities": {name: float(probabilities[i]) for i, name in enumerate(classes)},
        "model": config["model_name"], "gradcam_available": explanation["heatmap"] is not None,
        "heatmap": explanation["heatmap"], "overlay": explanation["overlay"],
        "processed_image": base64.b64encode(processed_buffer.getvalue()).decode("ascii"),
        "explanation_method": "Grad-CAM on the final convolutional activations before max-pooling" if explanation["heatmap"] else None,
        "review_required": True, "clinical_validation": False,
    }
