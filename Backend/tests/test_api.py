import io
from fastapi.testclient import TestClient
from PIL import Image
import numpy as np
import main

def image_bytes():
    out=io.BytesIO(); Image.new('RGB',(40,40),'gray').save(out,format='PNG'); return out.getvalue()

def test_health_and_unavailable_model():
    with TestClient(main.app) as client:
        assert client.get('/health').status_code == 200
        assert client.post('/api/predict',files={'file':('x.png',image_bytes(),'image/png')}).status_code == 503

def test_invalid_and_corrupted_images():
    with TestClient(main.app) as client:
        assert client.post('/api/predict',files={'file':('x.png',b'not image','image/png')}).status_code == 400
        assert client.post('/api/predict',files={'file':('x.svg',b'<svg/>','image/svg+xml')}).status_code == 415

def test_metrics_unavailable_without_artifact(monkeypatch):
    monkeypatch.setattr(main, 'METRICS_PATH', __import__('pathlib').Path('no-such-metrics.json'))
    with TestClient(main.app) as client:
        assert client.get('/api/metrics').json()['available'] is False

def test_rejects_oversize(monkeypatch):
    monkeypatch.setattr(main, 'MAX_UPLOAD_BYTES', 4)
    with TestClient(main.app) as client:
        assert client.post('/api/predict',files={'file':('x.png',image_bytes(),'image/png')}).status_code == 413

def test_valid_upload_schema_probabilities_and_gradcam(monkeypatch):
    class Model:
        def predict(self, tensor, verbose=0): return np.array([[0.8]])
    monkeypatch.setattr(main, 'preprocess_image', lambda image: np.zeros((1,224,224,3)))
    monkeypatch.setattr(main, 'explain', lambda *args, **kwargs: {'heatmap':'aGVhdA==','overlay':'b3ZlcmxheQ=='})
    with TestClient(main.app) as client:
        main.app.state.model=Model()
        response=client.post('/api/predict',files={'file':('x.png',image_bytes(),'image/png')})
        assert response.status_code == 200
        body=response.json()
        assert body['prediction'] == 'PNEUMONIA'
        assert body['probabilities']['NORMAL'] + body['probabilities']['PNEUMONIA'] == 1.0
        assert body['heatmap'] == 'aGVhdA==' and body['overlay'] == 'b3ZlcmxheQ=='
        assert body['model'] == 'MobileNetV2'
