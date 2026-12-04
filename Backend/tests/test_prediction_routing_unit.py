"""Mocked API routing tests; disease inference is replaced, validation ordering is asserted."""
import io
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

import main


def image_bytes():
    output = io.BytesIO()
    Image.fromarray(np.random.default_rng(17).integers(0, 256, (192, 192, 3), dtype=np.uint8)).save(output, format="PNG")
    return output.getvalue()


@pytest.mark.parametrize("disease_type,modality", [("mri", "brain_mri"), ("pneumonia", "chest_xray")])
@pytest.mark.parametrize("endpoint", ["/api/predict", "/api/explain"])
def test_validated_matching_modality_routes_to_selected_inference(monkeypatch, disease_type, modality, endpoint):
    calls = []
    monkeypatch.setattr(main, "validate_modality", lambda image: {
        "accepted": True, "detected_modality": modality, "confidence": 0.999, "distance": 0.1,
    })

    def fake_run(image, opacity, model, selected_type, include_gradcam):
        calls.append((selected_type, include_gradcam))
        return SimpleNamespace(
            status="success", disease_type=selected_type, prediction="NORMAL" if selected_type == "pneumonia" else "No Tumor",
            confidence=0.99, probabilities={"NORMAL": 0.99} if selected_type == "pneumonia" else {"No Tumor": 0.99},
            model="unit-test-model", heatmap="aGVhdA==" if include_gradcam else None,
            overlay="b3ZlcmxheQ==" if include_gradcam else None, gradcam_available=include_gradcam,
            explanation_method="Grad-CAM" if include_gradcam else None, explanation="unit-test explanation",
            processing_time_ms=1.0, disclaimer="test disclaimer",
        )

    monkeypatch.setattr(main, "run_inference", fake_run)
    with TestClient(main.app) as client:
        response = client.post(endpoint, data={"disease_type": disease_type}, files={"file": ("matching.png", image_bytes(), "image/png")})

    assert response.status_code == 200, response.text
    assert response.json()["disease_type"] == disease_type
    assert response.json()["prediction"] in {"NORMAL", "No Tumor"}
    assert calls == [(disease_type, True)]


@pytest.mark.parametrize("endpoint", ["/api/predict", "/api/explain"])
def test_rejected_image_never_reaches_inference_or_report_output(monkeypatch, endpoint):
    calls = []
    monkeypatch.setattr(main, "validate_modality", lambda image: {
        "accepted": False, "detected_modality": "unsupported_image", "confidence": 0.99,
    })
    monkeypatch.setattr(main, "run_inference", lambda *args: calls.append("inference"))
    monkeypatch.setattr(main, "explain", lambda *args, **kwargs: calls.append("gradcam"))

    with TestClient(main.app) as client:
        response = client.post(endpoint, data={"disease_type": "mri"}, files={"file": ("rejected.png", image_bytes(), "image/png")})

    detail = response.json()["detail"]
    assert response.status_code == 422
    assert detail["code"] == "UNSUPPORTED_IMAGE"
    assert detail["message"] == main.UNSUPPORTED_IMAGE_MESSAGE
    assert response.headers["content-type"].startswith("application/json")
    assert not {"prediction", "probabilities", "heatmap", "overlay", "pdf", "report"} & set(detail)
    assert calls == []
