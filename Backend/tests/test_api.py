import io
import pytest
from fastapi.testclient import TestClient
from PIL import Image
import numpy as np
import main

def image_bytes(size=160, image_format='PNG'):
    out=io.BytesIO(); Image.fromarray(np.arange(size*size*3, dtype=np.uint8).reshape(size,size,3)).save(out,format=image_format); return out.getvalue()

def test_invalid_and_corrupted_images():
    with TestClient(main.app) as client:
        blank = io.BytesIO()
        Image.new('RGB', (160, 160), 'black').save(blank, format='PNG')
        small = io.BytesIO()
        Image.new('RGB', (1, 1), 'gray').save(small, format='PNG')
        for name, content, mime, code in [
            ('corrupted.png', image_bytes()[:20], 'image/png', 'CORRUPTED_IMAGE'),
            ('x.svg', b'<svg/>', 'image/svg+xml', 'UNSUPPORTED_FILE_FORMAT'),
            ('blank.png', blank.getvalue(), 'image/png', 'BLANK_IMAGE'),
            ('small.png', small.getvalue(), 'image/png', 'IMAGE_TOO_SMALL'),
        ]:
            response = client.post('/api/predict', files={'file': (name, content, mime)})
            assert response.status_code == 400
            assert response.json()['detail']['code'] == code


def test_metrics_unavailable_without_artifact(monkeypatch):
    monkeypatch.setattr(main, 'INFERENCE_RUNTIME', 'legacy')
    monkeypatch.setattr(main, 'METRICS_PATH', __import__('pathlib').Path('no-such-metrics.json'))
    monkeypatch.setattr(main, 'load_artifacts', lambda model_id: (object(), ['NORMAL', 'PNEUMONIA'], {}))
    with TestClient(main.app) as client:
        assert client.get('/api/metrics').json()['available'] is False

def test_rejects_oversize(monkeypatch):
    monkeypatch.setattr(main, 'MAX_UPLOAD_BYTES', 4)
    with TestClient(main.app) as client:
        response = client.post('/api/predict', files={'file': ('x.png', image_bytes(), 'image/png')})
        assert response.status_code == 413
        assert response.json()['detail']['code'] == 'FILE_TOO_LARGE'

def test_valid_upload_schema_probabilities_and_gradcam(monkeypatch):
    monkeypatch.setattr(main, 'INFERENCE_RUNTIME', 'legacy')
    class Model:
        def predict(self, tensor, verbose=0): return np.array([[0.8]])
    monkeypatch.setattr(main, 'preprocess_image', lambda image, metadata=None: np.zeros((1,224,224,3)))
    monkeypatch.setattr(main, 'explain', lambda *args, **kwargs: {'heatmap':'aGVhdA==','overlay':'b3ZlcmxheQ=='})
    monkeypatch.setattr(main, 'validate_modality', lambda image: {'accepted': True, 'detected_modality': 'chest_xray', 'confidence': .99, 'distance': .1})
    monkeypatch.setattr(main, 'load_artifacts', lambda model_id: (Model(), ['NORMAL', 'PNEUMONIA'], {'model_label': 'MobileNetV2 (98% accuracy)', 'classification_threshold': .5}))
    with TestClient(main.app) as client:
        response=client.post('/api/predict',files={'file':('x.png',image_bytes(),'image/png')})
        assert response.status_code == 200
        body=response.json()
        assert body['prediction'] == 'PNEUMONIA'
        assert body['probabilities']['NORMAL'] + body['probabilities']['PNEUMONIA'] == 1.0
        assert body['heatmap'] == 'aGVhdA==' and body['overlay'] == 'b3ZlcmxheQ=='
        assert body['model'] == 'MobileNetV2 (98% accuracy)'

def test_rejected_modality_never_invokes_disease_or_explanation(monkeypatch):
    calls = {'predict': 0, 'explain': 0}
    monkeypatch.setattr(main, 'validate_modality', lambda image: {'accepted': False, 'detected_modality': 'unsupported_image', 'confidence': .99})
    monkeypatch.setattr(main, '_run_inference', lambda *args: calls.update(predict=calls['predict'] + 1))
    monkeypatch.setattr(main, 'explain', lambda *args, **kwargs: calls.update(explain=calls['explain'] + 1))
    with TestClient(main.app) as client:
        for route, fields in [('/api/predict', {'disease_type': 'mri'}), ('/api/explain', {'disease_type': 'mri'})]:
            response = client.post(route, data=fields, files={'file': ('x.png', image_bytes(), 'image/png')})
            assert response.status_code == 422
            detail = response.json()['detail']
            assert detail['code'] == 'UNSUPPORTED_IMAGE'
            assert detail['message'] == main.UNSUPPORTED_IMAGE_MESSAGE
            assert not {'detected_modality', 'suggested_test'} & set(detail)
            assert not {'prediction', 'probabilities', 'heatmap', 'overlay'} & set(detail)
    assert calls == {'predict': 0, 'explain': 0}

def test_cross_modality_rejected_before_inference(monkeypatch):
    called = []
    monkeypatch.setattr(main, 'validate_modality', lambda image: {'accepted': True, 'detected_modality': 'brain_mri', 'confidence': .99, 'distance': .1})
    monkeypatch.setattr(main, '_run_inference', lambda *args: called.append(True))
    with TestClient(main.app) as client:
        for route in ('/api/predict', '/api/explain'):
            response = client.post(route, data={'disease_type': 'pneumonia'}, files={'file': ('x.png', image_bytes(), 'image/png')})
            assert response.status_code == 422
            assert response.json()['detail']['code'] == 'MODALITY_MISMATCH'
            assert response.json()['detail']['suggested_test'] == 'mri'
            assert response.json()['detail']['detected_modality'] == 'brain_mri'
            assert 'Pneumonia analysis requires a chest X-ray.' in response.json()['detail']['message']
    assert called == []

def test_chest_xray_rejected_in_mri_mode(monkeypatch):
    called = []
    monkeypatch.setattr(main, 'validate_modality', lambda image: {'accepted': True, 'detected_modality': 'chest_xray', 'confidence': .99, 'distance': .1})
    monkeypatch.setattr(main, '_run_inference', lambda *args: called.append(True))
    with TestClient(main.app) as client:
        for route in ('/api/predict', '/api/explain'):
            response = client.post(route, data={'disease_type': 'mri'}, files={'file': ('x.png', image_bytes(), 'image/png')})
            assert response.status_code == 422
            assert response.json()['detail']['code'] == 'MODALITY_MISMATCH'
            assert response.json()['detail']['suggested_test'] == 'pneumonia'
            assert response.json()['detail']['detected_modality'] == 'chest_xray'
            assert 'Brain tumor analysis requires a brain MRI scan.' in response.json()['detail']['message']
    assert called == []

@pytest.mark.parametrize('reason', ['below_probability_threshold', 'beyond_max_cosine_distance'])
def test_uncertain_modality_has_no_switch_suggestion(monkeypatch, reason):
    monkeypatch.setattr(main, 'validate_modality', lambda image: {
        'accepted': False, 'detected_modality': 'brain_mri', 'rejection_reason': reason,
    })
    monkeypatch.setattr(main, 'run_inference', lambda *args: pytest.fail('Rejected scan reached inference'))
    with TestClient(main.app) as client:
        for route in ('/api/predict', '/api/explain'):
            response = client.post(route, files={'file': ('x.png', image_bytes(), 'image/png')})
            assert response.status_code == 422
            assert response.json()['detail'] == {
                'status': 'not_analyzable', 'code': 'UNCERTAIN_MODALITY', 'message': main.UNCERTAIN_IMAGE_MESSAGE,
            }


def test_missing_validator_fails_closed(monkeypatch):
    called = []
    monkeypatch.setattr(main, 'validate_modality', lambda image: (_ for _ in ()).throw(main.ValidatorUnavailable('missing')))
    monkeypatch.setattr(main, '_run_inference', lambda *args: called.append(True))
    with TestClient(main.app) as client:
        response = client.post('/api/predict', files={'file': ('x.png', image_bytes(), 'image/png')})
    assert response.status_code == 503
    assert response.json()['detail']['code'] == 'VALIDATION_SERVICE_UNAVAILABLE'
    assert response.json()['detail']['message'] == main.VALIDATOR_UNAVAILABLE_MESSAGE
    assert called == []

def test_static_webp_upload_reaches_validator(monkeypatch):
    called = []
    monkeypatch.setattr(main, 'validate_modality', lambda image: called.append(image.size) or {'accepted': False, 'detected_modality': 'unsupported_image', 'confidence': .9})
    with TestClient(main.app) as client:
        response = client.post('/api/predict', files={'file': ('misleading.jpg', image_bytes(image_format='WEBP'), 'image/webp')})
    assert response.status_code == 422
    assert response.json()['detail']['code'] == 'UNSUPPORTED_IMAGE'
    assert called == [(160, 160)]

def test_animated_webp_rejected_before_validator(monkeypatch):
    calls = []
    frame = Image.fromarray(np.arange(160*160*3, dtype=np.uint8).reshape(160,160,3))
    second = Image.fromarray(255 - np.asarray(frame))
    out = io.BytesIO(); frame.save(out, format='WEBP', save_all=True, append_images=[second], duration=100, loop=0)
    monkeypatch.setattr(main, 'validate_modality', lambda image: calls.append(True) or {'accepted': False, 'detected_modality': 'unsupported_image'})
    with TestClient(main.app) as client:
        response = client.post('/api/predict', files={'file': ('animated.webp', out.getvalue(), 'image/webp')})
    assert response.status_code == 400
    assert calls == []
