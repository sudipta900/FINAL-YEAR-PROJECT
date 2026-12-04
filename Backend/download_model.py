"""Fetch configured model artifacts at build time and verify their SHA-256."""
import hashlib
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from config import DEFAULT_MODEL_ID, INFERENCE_RUNTIME, MODEL_ARTIFACTS, MODEL_DIR, MODEL_PATH, VALIDATOR_DIR
from memory_monitor import snapshot as memory_snapshot

def download(model_id, artifact, url, expected, destination_override=None):
    memory_snapshot("model_download_start", model=model_id)
    destination = destination_override or (MODEL_PATH if model_id == DEFAULT_MODEL_ID else MODEL_DIR / artifact['file'])
    if not url.startswith('https://') or len(expected) != 64:
        raise SystemExit(f'{model_id}: set an HTTPS model URL and its 64-character SHA-256 checksum.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest=hashlib.sha256(); size=0
    with tempfile.NamedTemporaryFile(dir=destination.parent,delete=False,suffix='.part') as tmp:
        temp=Path(tmp.name)
        try:
            with urlopen(Request(url,headers={'User-Agent':'Lumina-XAI-model-fetch/1.0'}),timeout=60) as response:
                while True:
                    block=response.read(1024*1024)
                    if not block: break
                    size+=len(block)
                    if size > 1024*1024*1024: raise SystemExit('Model artifact exceeds the 1 GiB safety limit.')
                    digest.update(block); tmp.write(block)
            actual=digest.hexdigest()
            if actual != expected.lower(): raise SystemExit(f'{model_id}: SHA-256 verification failed (received {actual}).')
            temp.replace(destination)
            print(f'{model_id}: artifact verified and installed ({size} bytes, SHA-256 {actual}).')
            memory_snapshot("model_download_complete", model=model_id, bytes=size)
        finally:
            if temp.exists(): temp.unlink()

def download_onnx_artifacts():
    # This uses the same HTTPS and SHA-256 verified downloader as Keras assets.
    artifacts = [
        ('PNEUMONIA_ONNX', 'pneumonia/pneumonia_inference.onnx'),
        ('PNEUMONIA_GRADCAM', 'pneumonia/pneumonia_gradcam_config.json'),
        ('MRI_ONNX', 'mri/mri_inference.onnx'),
    ]
    for label, relative_path in artifacts:
        url = os.getenv(f'{label}_URL', '').strip()
        expected = os.getenv(f'{label}_SHA256', '').strip().lower()
        destination = MODEL_DIR.parent / relative_path
        if not url and not expected and destination.is_file():
            print(f'{label}: using artifact already present in the build.')
            continue
        if not url or len(expected) != 64:
            raise SystemExit(f'{label}: set {label}_URL and 64-character {label}_SHA256 in the Render environment.')
        download(label, {'file': destination.name}, url, expected, destination)

def download_validator_artifacts():
    """Use checked-in validator assets, or fetch the exact schema from configured URLs."""
    directory = VALIDATOR_DIR
    artifacts = [
        ('VALIDATOR_ONNX', 'medical_validator.onnx'),
        ('VALIDATOR_CALIBRATION', 'validator_calibration.json'),
        ('VALIDATOR_SHA256', 'sha256.json'),
        ('VALIDATOR_METRICS', 'test_metrics.json'),
    ]
    for key, filename in artifacts:
        destination = directory / filename
        url = os.getenv(f'{key}_URL', '').strip()
        checksum = os.getenv(f'{key}_SHA256', '').strip().lower()
        if not url and not checksum and destination.is_file():
            continue
        if not url and not checksum:
            raise SystemExit(f'{key}: required checked-in artifact is missing; configure its HTTPS URL and SHA-256.')
        if not url or len(checksum) != 64:
            raise SystemExit(f'{key}: configure both {key}_URL and 64-character {key}_SHA256.')
        download(key, {'file': filename}, url, checksum, destination)

def main():
    if INFERENCE_RUNTIME == 'onnx':
        download_onnx_artifacts()
        download_validator_artifacts()
        return
    require_all = os.getenv('REQUIRE_ALL_MODELS', '').strip().lower() in {'1', 'true', 'yes'}
    selected = {x.strip() for x in os.getenv('PRODUCTION_MODEL_IDS', DEFAULT_MODEL_ID).split(',') if x.strip()}
    unknown = selected - set(MODEL_ARTIFACTS)
    if unknown:
        raise SystemExit('Unknown PRODUCTION_MODEL_IDS: ' + ', '.join(sorted(unknown)))
    missing = []
    for model_id, artifact in MODEL_ARTIFACTS.items():
        if model_id not in selected:
            print(f'{model_id}: skipped (research comparison model).')
            continue
        suffix = model_id.upper()
        url = os.getenv(f'MODEL_ARTIFACT_URL_{suffix}', '').strip()
        expected = os.getenv(f'MODEL_SHA256_{suffix}', '').strip().lower()
        if model_id == DEFAULT_MODEL_ID:
            url = url or os.getenv('MODEL_ARTIFACT_URL', '').strip()
            expected = expected or os.getenv('MODEL_SHA256', '').strip().lower()
        if not url and not expected:
            destination = MODEL_PATH if model_id == DEFAULT_MODEL_ID else MODEL_DIR / artifact['file']
            if destination.is_file():
                print(f'{model_id}: using model artifact already present in the build.')
            elif require_all:
                missing.append(model_id)
            else:
                print(f'{model_id}: no URL configured; skipping.')
            continue
        download(model_id, artifact, url, expected)
    if missing:
        raise SystemExit('Missing model URLs/checksums for: ' + ', '.join(missing))

if __name__=='__main__': main()
