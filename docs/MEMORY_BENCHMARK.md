# Memory benchmark

## Results available now

The supplied Python 3.11 environment at `D:\model\.venv` contains PyTorch, torchvision, Pillow, NumPy, and psutil, but no FastAPI, TensorFlow, ONNX, or ONNX Runtime. The MRI model was strictly loaded and run directly, outside the API.

| Measurement | Observed |
|---|---:|
| MRI checkpoint | 59,399,685 bytes (56.65 MiB) |
| MRI parameter count | 14,847,044 |
| Four demo images, one from each class directory | all returned a prediction; Grad-CAM was available for all four |
| First demo Grad-CAM inference | 5,891.9 ms, 640.1 MiB process RSS |
| Next three demo Grad-CAM inferences | 737.6–729.1 ms, 648.0–649.2 MiB RSS |
| 20 repeated MRI inferences | each 699.4–725.3 ms; RSS 587.3–649.2 MiB |
| Linux container / cgroup memory | not available |
| Combined API RSS after an MRI request | 825.2 MiB (Windows `/health`) |
| Render peak memory | not available |

After configuring the local backend's `MRI_TORCH_SITE_PACKAGES` fallback, `GET /health` reported **865,177,600 bytes (825.2 MiB)** after an MRI request, then **431,517,696 bytes (411.4 MiB)** after the four-class API smoke run. These are Windows RSS snapshots, not a controlled peak measurement; cgroup memory was unavailable. The high snapshot is a clear warning against claiming this two-framework process fits under 512 MB.

RSS is the Windows process's reported resident set in the supplied model environment. It is not a 512 MB Render compatibility test and does not count a Linux cgroup limit. The sample images are smoke-test examples, not an accuracy evaluation. The prediction for each was checked for function only; this is not a model performance claim.

The measured Windows RSS exceeds 512 MiB. This makes the current PyTorch MRI runtime unsuitable as evidence for the free Render plan. ONNX Runtime conversion and source parity are now complete (see the two `*_ONNX_PARITY.json` reports), and the combined ONNX API returned both disease predictions and Grad-CAM in a local smoke run. A controlled peak-RSS run for the ONNX API and Linux cgroup testing remain unverified. No 512 MB pass is claimed.

## Reproducible profiler

Install backend dependencies in a local environment, start one production-mode API process, and run from `Backend`:

```powershell
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
python scripts/profile_memory.py --base-url http://127.0.0.1:8000 `
  --pneumonia-image 'D:\path\to\xray.jpg' `
  --mri-image 'D:\path\to\mri.jpg' --requests 20
```

The script records process RSS for each request and cgroup memory when Linux exposes it. Run it inside the same Linux container with a 512 MiB limit for a relevant local comparison. It issues at least 20 requests per supplied disease image; the first MRI request includes Grad-CAM and subsequent requests still request it, so Grad-CAM remains included in the stress run. The run does not synthesize missing images or report accuracy.

The backend also writes structured `memory_snapshot` log lines around FastAPI lifespan, TensorFlow/PyTorch runtime import, model initialization/download, inference, Grad-CAM, and queue overflow/timeout. Use these with the profile JSON to inspect startup, switching, and repeated-request behavior. `docs/MEMORY_BENCHMARK.json` is intentionally absent until a real API profiling run completes.
