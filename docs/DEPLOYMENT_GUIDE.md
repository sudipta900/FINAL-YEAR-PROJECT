# Deployment guide

## Render backend

Use the repository `render.yaml` blueprint. It creates a Python 3.11 web service rooted at `Backend`, installs `requirements.txt`, starts Uvicorn, and checks `/health`. Add the deployed frontend origin to `ALLOWED_ORIGINS`. Ensure the trained `lumina_model.keras`, class mapping, metadata, and evaluation JSON are available at runtime.

Model and dataset binaries are ignored by Git. If model size exceeds repository limits, place the artifact in controlled HTTPS object storage and set Render's `MODEL_ARTIFACT_URL` and `MODEL_SHA256` environment variables. The build runs `download_model.py`, which streams the artifact, verifies SHA-256, and installs it only when the checksum matches. Do not put signed private URLs in committed files. Never commit credentials or a public medical image dataset copy.

## Frontend

Configure `VITE_API_BASE_URL` to the backend origin at frontend build time, then use existing Vite build/deployment setup. Existing public frontend: https://final-year-project-x402.onrender.com. The backend deployment has not been performed or verified as part of this workspace change.

## Resource notes

TensorFlow CPU inference can exceed very small service memory limits. Measure cold start and memory on the selected plan. If the plan is insufficient, consider a compatible optimized inference runtime only after validating model outputs and retaining a Grad-CAM-capable gradient path. The current implementation uses TensorFlow to preserve Grad-CAM.
