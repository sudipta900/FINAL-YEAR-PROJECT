"""Real ONNX integration tests over prepared and original user-supplied datasets."""
import csv
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageOps

import main
from medical_validator import CLASSES, _load, is_available, validate_modality
from preprocessing import open_image


MRI_TEST_ROOT = Path(r"D:\testing images")
VALIDATOR_ROOT = Path(r"D:\Medical_Image_Validator")
OTHER_TEST_ROOT = VALIDATOR_ROOT / "testing_images"
CLASS_ORDER = ["brain_mri", "chest_xray", "unsupported_image"]
ALLOWED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def _image_paths(root):
    return sorted(path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in ALLOWED_SUFFIXES)


def _validate_path(path):
    return validate_modality(open_image(path.read_bytes()))


def _upload(client, endpoint, disease_type, path):
    suffix = path.suffix.lower()
    mime = "image/webp" if suffix == ".webp" else "image/png" if suffix == ".png" else "image/jpeg"
    return client.post(endpoint, data={"disease_type": disease_type},
                       files={"file": (path.name, path.read_bytes(), mime)})


def test_real_onnx_validator_schema_and_calibration_load():
    assert is_available(), "The exported validator artifacts must be installed for ONNX integration tests."
    session, config = _load()
    assert CLASSES == CLASS_ORDER
    assert config["input"]["layout"] == "NHWC"
    assert config["input"]["range"] == [0, 255]
    assert len(session.get_inputs()) == 1
    assert session.get_inputs()[0].name == "image"
    assert session.get_inputs()[0].shape[1:] == [160, 160, 3]
    assert session.get_inputs()[0].type == "tensor(float)"
    assert [(item.name, item.shape[1:]) for item in session.get_outputs()] == [
        ("Identity:0", [3]), ("Identity_1:0", [576])
    ]


def test_backend_reproduces_gate_metrics_and_original_preprocessing_on_heldout_test_split():
    assert is_available()
    manifest = VALIDATOR_ROOT / "results" / "dataset_manifest.csv"
    assert manifest.is_file(), f"Missing held-out source manifest: {manifest}"
    rows = []
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["split"] == "test"]
    assert len(rows) == 3098

    confusion = np.zeros((3, 3), dtype=np.int64)
    accepted_by_actual = np.zeros(3, dtype=np.int64)
    source_pixel_mismatches = 0
    for row in rows:
        original_path, prepared_path = Path(row["original"]), Path(row["path"])
        with Image.open(original_path) as source:
            source_160 = ImageOps.exif_transpose(source).convert("RGB").resize(
                (160, 160), Image.Resampling.BILINEAR)
            source_pixels = np.asarray(source_160, dtype=np.uint8)
        with Image.open(prepared_path) as prepared:
            prepared_pixels = np.asarray(ImageOps.exif_transpose(prepared).convert("RGB"), dtype=np.uint8)
        if not np.array_equal(source_pixels, prepared_pixels):
            source_pixel_mismatches += 1

        verdict = validate_modality(open_image(original_path.read_bytes()))
        actual = int(row["label"])
        predicted = CLASS_ORDER.index(verdict["detected_modality"])
        confusion[actual, predicted] += 1
        accepted_by_actual[actual] += int(verdict["accepted"])

    assert source_pixel_mismatches == 0
    expected_confusion = np.array([[1472, 0, 2], [0, 618, 0], [1, 0, 1005]])
    np.testing.assert_array_equal(confusion, expected_confusion)
    supported_recall = [accepted_by_actual[0] / 1474, accepted_by_actual[1] / 618]
    assert supported_recall == [1469 / 1474, 1.0]
    assert accepted_by_actual[2] == 0
    assert confusion[0, 1] == 0 and confusion[1, 0] == 0


def test_real_mri_and_chest_images_run_prediction_and_explanation_and_wrong_modes_reject(monkeypatch):
    monkeypatch.setattr(main, "INFERENCE_RUNTIME", "onnx")
    mri_paths = _image_paths(MRI_TEST_ROOT)
    assert len(mri_paths) == 24, f"Expected the 24 supplied MRI samples under {MRI_TEST_ROOT}, got {len(mri_paths)}"
    assert OTHER_TEST_ROOT.is_dir(), f"Testing image folder does not exist: {OTHER_TEST_ROOT}"
    other_paths = _image_paths(OTHER_TEST_ROOT)

    accepted_mri = [path for path in mri_paths if _validate_path(path)["accepted"]]
    rejected_mri = [path for path in mri_paths if not _validate_path(path)["accepted"]]
    assert len(accepted_mri) == 23
    assert len(rejected_mri) == 1

    chest_root = VALIDATOR_ROOT / "raw_dataset" / "chest_xray" / "test"
    normal_paths = sorted((chest_root / "NORMAL").glob("*"))
    pneumonia_paths = sorted((chest_root / "PNEUMONIA").glob("*"))
    assert normal_paths and pneumonia_paths, "Need held-out NORMAL and PNEUMONIA chest X-rays."
    chest_paths = [normal_paths[0], pneumonia_paths[0]]
    assert all(_validate_path(path)["accepted"] for path in chest_paths)
    hero_path = Path(__file__).resolve().parents[2] / "Frontend" / "public" / "images" / "hero-radiology.png"
    assert hero_path.is_file() and not _validate_path(hero_path)["accepted"]

    with TestClient(main.app) as client:
        health = client.get("/health")
        assert health.status_code == 200 and health.json()["validation_available"] is True

        # Every manual MRI is sent in both selected modes. Accepted MRI examples
        # reach the actual MRI classifier only for MRI selection; the other mode rejects.
        for path in mri_paths:
            verdict = _validate_path(path)
            correct = _upload(client, "/api/predict", "mri", path)
            if verdict["accepted"]:
                assert correct.status_code == 200, (path.name, correct.text)
                body = correct.json()
                assert body["disease_type"] == "mri"
                assert body["prediction"] in {"glioma", "meningioma", "pituitary", "notumor"}
                assert body["probabilities"] and body["gradcam_available"] is True
                assert body["heatmap"] and body["overlay"]
                wrong = _upload(client, "/api/predict", "pneumonia", path)
                assert wrong.status_code == 422
                assert wrong.json()["detail"]["code"] == "MODALITY_MISMATCH"
                assert wrong.json()["detail"]["detected_modality"] == "brain_mri"
                assert wrong.json()["detail"]["suggested_test"] == "mri"
                assert not {"prediction", "probabilities", "heatmap", "overlay"} & set(wrong.json()["detail"])
            else:
                for mode in ("mri", "pneumonia"):
                    for endpoint in ("/api/predict", "/api/explain"):
                        rejected = _upload(client, endpoint, mode, path)
                        assert rejected.status_code == 422
                        assert rejected.json()["detail"]["code"] == "UNSUPPORTED_IMAGE"
                        assert not {"prediction", "probabilities", "heatmap", "overlay", "pdf", "report"} & set(rejected.json()["detail"])

        # Also consume any later additions to the user's originally empty test folder.
        for path in other_paths:
            verdict = _validate_path(path)
            if verdict["accepted"]:
                correct_mode = "mri" if verdict["detected_modality"] == "brain_mri" else "pneumonia"
                accepted = _upload(client, "/api/predict", correct_mode, path)
                assert accepted.status_code == 200, (path.name, accepted.text)
                assert accepted.json()["gradcam_available"] is True
                wrong_mode = "pneumonia" if correct_mode == "mri" else "mri"
                rejected = _upload(client, "/api/predict", wrong_mode, path)
                assert rejected.status_code == 422
                assert rejected.json()["detail"]["code"] == "MODALITY_MISMATCH"
            else:
                for mode in ("mri", "pneumonia"):
                    for endpoint in ("/api/predict", "/api/explain"):
                        rejected = _upload(client, endpoint, mode, path)
                        assert rejected.status_code == 422
                        assert rejected.json()["detail"]["code"] in {"UNSUPPORTED_IMAGE", "UNCERTAIN_MODALITY"}
                        assert not {"prediction", "probabilities", "heatmap", "overlay", "pdf", "report"} & set(rejected.json()["detail"])

        # Exercise actual Grad-CAM explanation in MRI mode on a supported image.
        explanation = _upload(client, "/api/explain", "mri", accepted_mri[0])
        assert explanation.status_code == 200
        assert explanation.json()["gradcam_available"] is True
        assert explanation.json()["heatmap"] and explanation.json()["overlay"]

        # Held-out original chest films: correct mode predicts and explains; MRI mode rejects.
        for path in chest_paths:
            for endpoint in ("/api/predict", "/api/explain"):
                correct = _upload(client, endpoint, "pneumonia", path)
                assert correct.status_code == 200, (path.name, endpoint, correct.text)
                body = correct.json()
                assert body["disease_type"] == "pneumonia"
                if endpoint == "/api/predict":
                    assert body["prediction"] in {"NORMAL", "PNEUMONIA"}
                    assert set(body["probabilities"]) == {"NORMAL", "PNEUMONIA"}
                    if path.parent.name == "NORMAL":
                        assert body["prediction"] == "NORMAL", (path.name, body["probabilities"])
                    else:
                        assert body["prediction"] == "PNEUMONIA", (path.name, body["probabilities"])
                assert body["gradcam_available"] is True
                wrong = _upload(client, endpoint, "mri", path)
                assert wrong.status_code == 422
                assert wrong.json()["detail"]["code"] == "MODALITY_MISMATCH"
                assert not {"prediction", "probabilities", "heatmap", "overlay", "pdf", "report"} & set(wrong.json()["detail"])

        for endpoint in ("/api/predict", "/api/explain"):
            rejected = _upload(client, endpoint, "mri", hero_path)
            assert rejected.status_code == 422
            assert rejected.json()["detail"]["code"] == "UNSUPPORTED_IMAGE"
            assert rejected.json()["detail"]["message"] == main.UNSUPPORTED_IMAGE_MESSAGE
