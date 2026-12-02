"""Grad-CAM utilities for the binary sigmoid MobileNetV2 classifier."""
import base64
import logging
from io import BytesIO
import numpy as np
from PIL import Image
from memory_monitor import snapshot as memory_snapshot

logger = logging.getLogger(__name__)


def render_cam(cam, original: Image.Image, opacity: float = 0.45) -> dict:
    """Render a positive CAM tensor/array as heatmap and image overlay."""
    if hasattr(cam, "detach"):
        cam = cam.detach().float().cpu().numpy()
    cam = np.asarray(cam, dtype=np.float32)
    peak = float(np.nanmax(cam)) if cam.size else 0.0
    if not np.isfinite(peak) or peak <= 1e-12:
        return {"heatmap": None, "overlay": None}
    cam = np.clip(cam / peak, 0, 1)
    gray = Image.fromarray(np.uint8(cam * 255)).resize(original.size, Image.Resampling.BILINEAR)
    x = np.asarray(gray, dtype=np.float32) / 255
    colors = np.stack([np.clip(1.5*x, 0, 1), np.clip(1.5-np.abs(2*x-1)*1.5, 0, 1), np.clip(1.2-1.5*x, 0, 1)], axis=-1)
    heat = Image.fromarray(np.uint8(colors * 255), "RGB")
    overlay = Image.blend(original.convert("RGB"), heat, float(np.clip(opacity, 0, 1)))
    def encode(image):
        buff = BytesIO(); image.save(buff, format="JPEG", quality=88)
        return base64.b64encode(buff.getvalue()).decode("ascii")
    return {"heatmap": encode(heat), "overlay": encode(overlay)}

def _find_last_conv(model):
    for layer in reversed(model.layers):
        if hasattr(layer, "layers"):
            found = _find_last_conv(layer)
            if found is not None:
                return found
        if isinstance(layer, __import__("tensorflow").keras.layers.Conv2D):
            return layer
    return None

def explain(model, input_tensor, original: Image.Image, opacity: float = 0.45) -> dict:
    import tensorflow as tf
    memory_snapshot("pneumonia_gradcam_start")
    try:
        # Find the nested convolutional backbone and preserve any preprocessing
        # layers that appear before it in the full model.
        base = next((layer for layer in reversed(model.layers) if hasattr(layer, "layers") and _find_last_conv(layer) is not None), None)
        if base is None: return {"heatmap": None, "overlay": None}
        conv = _find_last_conv(base)
        base_index = model.layers.index(base)
        prefix_tensor = model.inputs if base_index == 0 else model.layers[base_index - 1].output
        preprocess_model = tf.keras.Model(model.inputs, prefix_tensor)
        score_tensor = base.output
        for layer in model.layers[base_index + 1:]:
            score_tensor = layer(score_tensor)
        feature_model = tf.keras.Model(base.input, [conv.output, score_tensor])

        with tf.GradientTape() as tape:
            backbone_input = preprocess_model(input_tensor, training=False)
            conv_output, score = feature_model(backbone_input, training=False)
            target = score[:, 0] if float(score[0, 0].numpy()) >= 0.5 else 1.0 - score[:, 0]
        grads = tape.gradient(target, conv_output)
        if grads is None:
            return {"heatmap": None, "overlay": None}
        weights = tf.reduce_mean(grads, axis=(1, 2))
        cam = tf.reduce_sum(conv_output * weights[:, None, None, :], axis=-1)[0]
        cam = tf.maximum(cam, 0).numpy()
        peak = float(cam.max()) if cam.size else 0
        if not np.isfinite(peak) or peak <= 1e-8:
            return {"heatmap": None, "overlay": None}
        cam = np.uint8(np.clip(cam / peak * 255, 0, 255))
        heat = Image.fromarray(cam).resize(original.size, Image.Resampling.BILINEAR)
        # Pure NumPy color map keeps OpenCV optional in runtime.
        x = np.asarray(heat, dtype=np.float32) / 255
        colors = np.stack([np.clip(1.5*x, 0, 1), np.clip(1.5-abs(2*x-1)*1.5, 0, 1), np.clip(1.2-1.5*x, 0, 1)], axis=-1)
        heat_rgb = Image.fromarray(np.uint8(colors * 255), "RGB")
        overlay = Image.blend(original.convert("RGB"), heat_rgb, float(np.clip(opacity, 0, 1)))
        def encode(image):
            buff = BytesIO(); image.save(buff, format="JPEG", quality=88)
            return base64.b64encode(buff.getvalue()).decode("ascii")
        return {"heatmap": encode(heat_rgb), "overlay": encode(overlay)}
    except Exception:
        logger.exception("Grad-CAM generation failed")
        return {"heatmap": None, "overlay": None}
    finally:
        memory_snapshot("pneumonia_gradcam_complete")
