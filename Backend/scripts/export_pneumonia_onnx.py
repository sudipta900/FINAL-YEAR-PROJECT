"""Export the selected Keras pneumonia model and its analytic Grad-CAM head."""
import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import config
from config import MODEL_DIR
from predict import load_artifacts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="mobilenetv2_98")
    parser.add_argument("--output", type=Path, default=MODEL_DIR / "pneumonia_inference.onnx")
    parser.add_argument("--opset", type=int, default=15)
    args = parser.parse_args()
    import tensorflow as tf
    import tf2onnx

    model, classes, metadata = load_artifacts(args.model)
    nested = next((layer for layer in model.layers if hasattr(layer, "layers") and
                   any(isinstance(child, tf.keras.layers.Conv2D) for child in layer.layers)), None)
    if nested is None:
        raise ValueError("Expected a nested convolutional feature extractor for pneumonia Grad-CAM.")
    last_conv = next(child for child in reversed(nested.layers)
                     if isinstance(child, tf.keras.layers.Conv2D))
    conv_index = nested.layers.index(last_conv)
    batch_norm = nested.layers[conv_index + 1]
    post_activation = nested.layers[conv_index + 2]
    if not isinstance(batch_norm, tf.keras.layers.BatchNormalization):
        raise ValueError("Expected BatchNormalization directly after the final convolution.")
    if not isinstance(post_activation, tf.keras.layers.ReLU) or post_activation.max_value is None:
        raise ValueError("Expected a bounded ReLU after the final BatchNormalization.")
    conv_model = tf.keras.Model(nested.input, last_conv.output)

    # Replay the top-level graph so the nested backbone's last convolution
    # activation is connected to the original embedded preprocessing input.
    value = model.inputs[0]
    activation = None
    for layer in model.layers[1:]:
        previous = value
        value = layer(previous, training=False) if isinstance(layer, tf.keras.Model) else layer(previous)
        if layer is nested:
            activation = conv_model(previous, training=False)
    if activation is None:
        raise RuntimeError("Could not expose the selected final convolution activation.")
    combined = tf.keras.Model(model.inputs, [activation, value])
    dense = next((layer for layer in model.layers if isinstance(layer, tf.keras.layers.Dense)), None)
    if dense is None or dense.units != 1 or dense.activation.__name__ != "sigmoid":
        raise ValueError("Only the inspected one-unit sigmoid classifier supports this analytical Grad-CAM export.")
    kernel = dense.get_weights()[0][:, 0].astype("float32").tolist()
    bn_weights = batch_norm.get_weights()
    channel_count = len(kernel)
    weight_index = 0
    if batch_norm.scale:
        gamma = bn_weights[weight_index]
        weight_index += 1
    else:
        gamma = tf.ones((channel_count,), dtype=tf.float32).numpy()
    if batch_norm.center:
        beta = bn_weights[weight_index]
        weight_index += 1
    else:
        beta = tf.zeros((channel_count,), dtype=tf.float32).numpy()
    moving_mean, moving_variance = bn_weights[weight_index:weight_index + 2]
    bn_scale = gamma / (moving_variance + float(batch_norm.epsilon)) ** 0.5
    bn_offset = beta - moving_mean * bn_scale

    input_signature = [tf.TensorSpec([None, 224, 224, 3], tf.float32, name="image")]

    @tf.function(input_signature=input_signature)
    def serve(image):
        activations, probability = combined(image, training=False)
        return {"last_conv_activation": activations, "probability": probability}

    args.output.parent.mkdir(parents=True, exist_ok=True)
    tf2onnx.convert.from_function(serve, input_signature=input_signature,
                                  opset=args.opset, output_path=str(args.output))
    gradcam_config = {
        "model_name": metadata.get("model_name", "MobileNetV2"),
        "input_layout": "NHWC", "input_shape": [224, 224, 3],
        "classes": classes,
        "classification_threshold": float(metadata.get("classification_threshold", 0.5)),
        "positive_class_index": 1, "last_conv_layer": last_conv.name,
        "dense_sigmoid_kernel": kernel,
        "batch_norm_scale": bn_scale.astype("float32").tolist(),
        "batch_norm_offset": bn_offset.astype("float32").tolist(),
        "post_activation_max": float(post_activation.max_value),
        "gradcam_method": "True Grad-CAM at final Conv2D output, with analytic BatchNorm/ReLU6 and GAP/sigmoid classifier gradients",
        "onnx_input_preprocessing": {
            "method": "mobilenet_v2_preprocess_input",
            "resize_interpolation": "bilinear",
            "input_pixel_range": [0, 255],
            "output_pixel_range": [-1, 1],
            "scale": 1.0 / 127.5,
            "offset": -1.0,
        },
        "preprocessing": "Backend resizes RGB pixels with Pillow bilinear and applies the MobileNetV2 transform (x / 127.5 - 1) before NHWC float32 ONNX inference.",
    }
    config_path = args.output.with_name("pneumonia_gradcam_config.json")
    config_path.write_text(json.dumps(gradcam_config, indent=2), encoding="utf-8")
    print(f"Exported {args.output} ({args.output.stat().st_size} bytes)")
    print(f"Saved Grad-CAM head/config to {config_path}")


if __name__ == "__main__":
    main()
