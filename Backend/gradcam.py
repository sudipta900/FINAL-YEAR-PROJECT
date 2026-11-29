"""Grad-CAM utilities for the binary sigmoid MobileNetV2 classifier."""
import base64
from io import BytesIO
import numpy as np
from PIL import Image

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
    try:
        base = model.get_layer("mobilenetv2_base")
        classifier = model.get_layer("classifier_head")
    except ValueError:
        return {"heatmap": None, "overlay": None}
    conv = _find_last_conv(base)
    if conv is None: return {"heatmap": None, "overlay": None}
    try:
        feature_model = tf.keras.Model(base.input, conv.output)
        with tf.GradientTape() as tape:
            conv_output = feature_model(input_tensor, training=False)
            score = classifier(base(input_tensor, training=False), training=False)
            # For sigmoid p(PNEUMONIA), NORMAL is 1-p and PNEUMONIA is p.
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
        return {"heatmap": None, "overlay": None}
