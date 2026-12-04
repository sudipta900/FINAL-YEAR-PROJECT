"""Compare an exported model with its source framework on representative images."""
import argparse
import json
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


def image_paths(root, classes):
    paths = []
    for class_name in classes:
        directory = root / class_name
        path = next((p for p in sorted(directory.rglob("*")) if p.suffix.lower() in {".jpg", ".jpeg", ".png"}), None)
        if path is None:
            raise FileNotFoundError(f"No representative image found for class folder: {directory}")
        paths.append((class_name, path))
    return paths


def make_session(path):
    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    opts.enable_mem_pattern = False
    return ort.InferenceSession(str(path), sess_options=opts, providers=["CPUExecutionProvider"])


def verify_mri(root, onnx_path):
    import numpy as np
    from PIL import Image
    import config  # Loads the local .env Torch path for this conversion-only process.
    from mri_runtime import load_mri_model, prepare_mri_image

    model, config = load_mri_model()
    import torch
    session = make_session(onnx_path)
    results, probability_diffs, cam_diffs = [], [], []
    for folder_class, path in image_paths(root, config["class_names"]):
        with Image.open(path) as image:
            _, tensor = prepare_mri_image(image, config)
        ort_start = time.perf_counter()
        activation_np, logits_np, head_gradient_np = session.run(
            ["last_conv_activation", "logits", "head_gradient"],
            {"image": tensor.numpy()},
        )
        ort_ms = (time.perf_counter() - ort_start) * 1000

        activation = model.features[:30](tensor).detach().requires_grad_(True)
        pooled = model.pool(model.features[30:](activation)).flatten(1)
        logits = model.head(pooled)
        class_index = int(logits.detach().argmax(1).item())
        grad_activation, grad_pooled = torch.autograd.grad(logits[0, class_index], (activation, pooled))
        torch_probability = torch.softmax(logits.detach()[0], dim=0).cpu().numpy()
        onnx_probability = torch.softmax(torch.from_numpy(logits_np[0]), dim=0).numpy()
        probability_diffs.extend(np.abs(torch_probability - onnx_probability).tolist())

        torch_cam = (grad_activation.mean((2, 3), keepdim=True) * activation).sum(1).relu()[0].detach().cpu().numpy()
        # Max-pool distributes the pooled gradient to one of four locations.
        # Its spatial mean is d(logit)/d(GAP) divided by 14*14; scale cancels on CAM normalization.
        onnx_weights = head_gradient_np[0, class_index] / 196.0
        onnx_cam = np.maximum((activation_np[0] * onnx_weights[:, None, None]).sum(0), 0)
        torch_cam /= max(float(torch_cam.max()), 1e-12)
        onnx_cam /= max(float(onnx_cam.max()), 1e-12)
        map_diff = np.abs(torch_cam - onnx_cam)
        cam_diffs.append({"max_abs": float(map_diff.max()), "mean_abs": float(map_diff.mean())})

        torch_prediction = config["class_names"][int(torch_probability.argmax())]
        onnx_prediction = config["class_names"][int(onnx_probability.argmax())]
        results.append({"sample_folder": folder_class, "file": path.name,
                        "torch_prediction": torch_prediction, "onnx_prediction": onnx_prediction,
                        "predictions_agree": torch_prediction == onnx_prediction,
                        "torch_gradcam_available": bool(torch_cam.max() > 0),
                        "onnx_gradcam_available": bool(onnx_cam.max() > 0),
                        "onnx_latency_ms": round(ort_ms, 2), "probabilities": {c: float(onnx_probability[i]) for i, c in enumerate(config["class_names"])}})

    agreement = all(row["predictions_agree"] for row in results)
    return {"disease_type": "mri", "onnx_file": str(onnx_path), "input_layout": "NCHW",
            "samples": results, "all_predictions_agree": agreement,
            "max_probability_difference": max(probability_diffs),
            "mean_probability_difference": float(np.mean(probability_diffs)),
            "gradcam_map_max_abs_difference": max(x["max_abs"] for x in cam_diffs),
            "gradcam_map_mean_abs_difference": float(np.mean([x["mean_abs"] for x in cam_diffs])),
            "test_scope": "one smoke-test image per demo class; not an accuracy evaluation"}


def verify_pneumonia(image_paths_to_check, onnx_path):
    import numpy as np
    from PIL import Image, ImageOps
    import config
    import tensorflow as tf
    from predict import load_artifacts

    model, classes, metadata = load_artifacts("mobilenetv2_98")
    nested = model.layers[2]
    last_conv = next(layer for layer in reversed(nested.layers) if isinstance(layer, tf.keras.layers.Conv2D))
    base_index = model.layers.index(nested)
    prefix = tf.keras.Model(model.inputs, model.layers[base_index - 1].output) if base_index else None
    feature_model = tf.keras.Model(nested.input, [last_conv.output, nested.output])
    tail = model.layers[base_index + 1:]
    session = make_session(onnx_path)
    gradcam_config = json.loads(onnx_path.with_name("pneumonia_gradcam_config.json").read_text(encoding="utf-8"))
    kernel = np.asarray(gradcam_config["dense_sigmoid_kernel"], dtype=np.float32)
    bn_scale = np.asarray(gradcam_config["batch_norm_scale"], dtype=np.float32)
    bn_offset = np.asarray(gradcam_config["batch_norm_offset"], dtype=np.float32)
    relu_max = float(gradcam_config["post_activation_max"])
    threshold = float(gradcam_config["classification_threshold"])
    results, probability_diffs, cam_diffs = [], [], []

    preprocessing = gradcam_config.get("onnx_input_preprocessing", {})
    scale = float(preprocessing.get("scale", 0))
    offset = float(preprocessing.get("offset", 0))
    if preprocessing.get("method") != "mobilenet_v2_preprocess_input" or not np.isclose(scale, 1 / 127.5) or not np.isclose(offset, -1):
        raise ValueError("Pneumonia ONNX preprocessing metadata is missing or invalid.")

    for path in image_paths_to_check:
        with Image.open(path) as raw:
            image = ImageOps.exif_transpose(raw).convert("RGB")
            image = image.resize((224, 224), Image.Resampling.BILINEAR)
            tensor = np.expand_dims(np.asarray(image, dtype=np.float32), 0)
        onnx_tensor = tensor * scale + offset
        ort_start = time.perf_counter()
        names = [output.name for output in session.get_outputs()]
        activation_name = next(name for name in names if "last_conv_activation" in name.lower())
        probability_name = next(name for name in names if "probability" in name.lower())
        ort_activation, ort_probability = session.run([activation_name, probability_name], {"image": onnx_tensor})
        ort_ms = (time.perf_counter() - ort_start) * 1000

        with tf.GradientTape() as tape:
            value = prefix(tensor, training=False) if prefix is not None else tensor
            original_activation, value = feature_model(value, training=False)
            for layer in tail:
                value = layer(value, training=False) if isinstance(layer, tf.keras.Model) else layer(value)
            original_probability = value
            is_positive = float(original_probability[0, 0].numpy()) >= threshold
            target = original_probability[:, 0] if is_positive else 1.0 - original_probability[:, 0]
        original_gradient = tape.gradient(target, original_activation)
        original_weights = tf.reduce_mean(original_gradient, axis=(1, 2))
        original_cam = tf.nn.relu(tf.reduce_sum(original_activation * original_weights[:, None, None, :], axis=-1))[0].numpy()

        score = float(ort_probability[0, 0])
        sign = 1.0 if score >= threshold else -1.0
        pre_activation = ort_activation * bn_scale[None, None, None, :] + bn_offset[None, None, None, :]
        derivative_mask = ((pre_activation > 0.0) & (pre_activation < relu_max)).astype(np.float32)
        # Exact chain rule through final BatchNorm/ReLU6 and GAP/Dense/Sigmoid.
        # The sigmoid factor and 1/(7*7) are positive global scales and cancel after CAM normalization.
        gradient = sign * kernel[None, None, None, :] * bn_scale[None, None, None, :] * derivative_mask
        weights = gradient.mean(axis=(1, 2), keepdims=True)
        onnx_cam = np.maximum((ort_activation * weights).sum(axis=-1)[0], 0.0)
        original_cam /= max(float(original_cam.max()), 1e-12)
        onnx_cam /= max(float(onnx_cam.max()), 1e-12)
        cam_diff = np.abs(original_cam - onnx_cam)
        cam_diffs.append({"max_abs": float(cam_diff.max()), "mean_abs": float(cam_diff.mean())})

        original_score = float(original_probability[0, 0].numpy())
        probability_diffs.append(abs(original_score - score))
        original_class = classes[1] if original_score >= threshold else classes[0]
        onnx_class = classes[1] if score >= threshold else classes[0]
        results.append({"file": path.name, "keras_prediction": original_class, "onnx_prediction": onnx_class,
                        "predictions_agree": original_class == onnx_class,
                        "keras_gradcam_available": bool(float(original_cam.max()) > 0),
                        "onnx_gradcam_available": bool(float(onnx_cam.max()) > 0),
                        "keras_score": original_score, "onnx_score": score,
                        "onnx_latency_ms": round(ort_ms, 2)})
    return {"disease_type": "pneumonia", "onnx_file": str(onnx_path), "input_layout": "NHWC",
            "samples": results, "all_predictions_agree": all(x["predictions_agree"] for x in results),
            "max_probability_difference": max(probability_diffs), "mean_probability_difference": float(np.mean(probability_diffs)),
            "gradcam_map_max_abs_difference": max(x["max_abs"] for x in cam_diffs),
            "gradcam_map_mean_abs_difference": float(np.mean([x["mean_abs"] for x in cam_diffs])),
            "test_scope": "parity only; the image set is not a pneumonia accuracy evaluation"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--disease", choices=["mri", "pneumonia"], default="mri")
    parser.add_argument("--images-root", type=Path, default=Path(r"D:\MRI_Final_Project\Training_Demo"))
    parser.add_argument("--image", type=Path, action="append", default=[])
    parser.add_argument("--onnx", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.onnx is None:
        args.onnx = BACKEND / "models" / ("mri" if args.disease == "mri" else "pneumonia") / ("mri_inference.onnx" if args.disease == "mri" else "pneumonia_inference.onnx")
    if args.output is None:
        args.output = BACKEND.parent / "docs" / ("MRI_ONNX_PARITY.json" if args.disease == "mri" else "PNEUMONIA_ONNX_PARITY.json")
    if not args.onnx.is_file():
        raise FileNotFoundError(f"ONNX model not found: {args.onnx}")
    if args.disease == "mri":
        report = verify_mri(args.images_root, args.onnx)
    else:
        images = args.image or [BACKEND.parent / "Frontend" / "public" / "images" / "sample-chest-xray.png"]
        missing = [path for path in images if not path.is_file()]
        if missing: raise FileNotFoundError(f"Parity images not found: {missing}")
        report = verify_pneumonia(images, args.onnx)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["all_predictions_agree"]:
        raise SystemExit("ONNX prediction parity failed.")


if __name__ == "__main__":
    main()
