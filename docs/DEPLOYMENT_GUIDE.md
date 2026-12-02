# Production deployment

## Runtime status

The production configuration now selects a CPU-only ONNX Runtime path for both pneumonia and MRI. It does not import TensorFlow or PyTorch in that path. The ONNX exports preserve the existing model weights and provide analytic Grad-CAM at the same convolution layers as the source models.

Local verification passed for the pneumonia sample and for one MRI sample from each of the four demo classes. ONNX/source probability differences and normalized Grad-CAM differences are recorded in `PNEUMONIA_ONNX_PARITY.json` and `MRI_ONNX_PARITY.json`. A FastAPI smoke run returned HTTP 200 with Grad-CAM for both a pneumonia sample and an MRI sample. These are parity and smoke checks, not new accuracy evaluations.

**Render is not yet deployment-ready.** The ONNX model files are excluded from Git, and no model artifact has been uploaded or published. You must place the three runtime artifacts on an authorized HTTPS host and add their URL and SHA-256 values to the Render service environment. The 512 MB Linux memory limit also has not been measured in this workspace. No Render deploy has been made.

## Host model artifacts

Host these exact files over HTTPS:

- `Backend/models/pneumonia/pneumonia_inference.onnx`
- `Backend/models/pneumonia/pneumonia_gradcam_config.json`
- `Backend/models/mri/mri_inference.onnx`

Keep them private if required by your project/data policy. The URLs must allow the Render build to download the files without interactive login. The downloader streams each file to disk, verifies SHA-256, and atomically installs it. It does not commit or publish artifacts.

Calculate checksums in PowerShell:

```powershell
Get-FileHash Backend/models/pneumonia/pneumonia_inference.onnx -Algorithm SHA256
Get-FileHash Backend/models/pneumonia/pneumonia_gradcam_config.json -Algorithm SHA256
Get-FileHash Backend/models/mri/mri_inference.onnx -Algorithm SHA256
```

Set these Render environment variables on `lumina-xai-api`:

| Variable | Value |
| --- | --- |
| `INFERENCE_RUNTIME` | `onnx` |
| `PNEUMONIA_ONNX_URL` | HTTPS URL for `pneumonia_inference.onnx` |
| `PNEUMONIA_ONNX_SHA256` | Its 64-character SHA-256 |
| `PNEUMONIA_GRADCAM_URL` | HTTPS URL for `pneumonia_gradcam_config.json` |
| `PNEUMONIA_GRADCAM_SHA256` | Its 64-character SHA-256 |
| `MRI_ONNX_URL` | HTTPS URL for `mri_inference.onnx` |
| `MRI_ONNX_SHA256` | Its 64-character SHA-256 |

Checksums for the current local exports (use only when hosting these exact files):

```text
PNEUMONIA_ONNX_SHA256=97211956343103991E3B5BCB1DA5DC53CD3145B038879D7A927CB4A4D1997ADC
PNEUMONIA_GRADCAM_SHA256=B954CFA1451EB88BF368BAEA488FEE3D11E942BE586BCD458156C5B8A46D2BBD
MRI_ONNX_SHA256=C35049F4ABB22C09FD39472186406A580AB3921A6C4FB3A9AAC2CAFAA7006DBA
```

`render.yaml` preserves the current service names and free plan. It installs the production-only requirements with the same Python interpreter used to start the service, fetches and verifies the ONNX artifacts at build time, and runs one Uvicorn worker. Push only after the artifacts have been hosted and these environment values are set in Render. Then inspect Render build logs, `/health`, inference for both diseases, and service memory metrics. Free-instance filesystem changes may be discarded on rebuild, so artifacts are fetched again on each build.

## Local run

For the existing framework development runtime, set `INFERENCE_RUNTIME=legacy` (the default) and follow the Windows setup in `requirements.txt`. To use the ONNX runtime locally, install `requirements-production.txt`, ensure the three ONNX files and their JSON configs are present, and run:

```powershell
Set-Location .\Backend
$env:INFERENCE_RUNTIME = 'onnx'
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

For the frontend, set `Frontend/.env` to `VITE_API_BASE_URL=http://127.0.0.1:8000`, then run `pnpm install --frozen-lockfile` and `pnpm dev` from `Frontend`. `.env` files are ignored by Git.

## Memory and medical limitations

The memory snapshots in this workspace do not establish Render's Linux cgroup peak. The required 512 MB memory-limited run remains **NOT VERIFIED**. Do not claim the service fits until a Linux run or Render metrics show the peak below the instance limit. MRI benchmark metrics are sourced from the saved evaluation configuration; external generalization and clinical validation are not established. Model confidence and Grad-CAM must not be treated as a diagnosis or tumor segmentation.
