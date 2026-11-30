# Deployment guide

## Render backend

Use the repository `render.yaml` Blueprint. It creates a Python 3.11 web service rooted at `Backend`, installs `requirements.txt`, downloads and verifies the model artifacts, starts Uvicorn, and checks `/health`.

### Upload the four model artifacts

The `.keras` model files are excluded from Git. Put each file in HTTPS object storage that provides a direct download URL, then configure the URL and SHA-256 variables below in the Render service's Environment page. Do not commit private or temporary signed URLs to the repository.

| Model | Render URL variable | Render checksum variable |
| --- | --- | --- |
| MobileNetV2, 98% | `MODEL_ARTIFACT_URL_MOBILENETV2_98` | `MODEL_SHA256_MOBILENETV2_98` |
| MobileNetV2, 97.46% | `MODEL_ARTIFACT_URL_MOBILENETV2_97` | `MODEL_SHA256_MOBILENETV2_97` |
| DenseNet121 | `MODEL_ARTIFACT_URL_DENSENET121` | `MODEL_SHA256_DENSENET121` |
| EfficientNetB0 | `MODEL_ARTIFACT_URL_EFFICIENTNETB0` | `MODEL_SHA256_EFFICIENTNETB0` |

On Windows, get each checksum with `Get-FileHash Backend/models/pneumonia/<model-file>.keras -Algorithm SHA256`. Copy the 64-character `Hash` value into the matching Render variable. `REQUIRE_ALL_MODELS=true` makes the build stop if any URL or checksum is missing. The downloader verifies every file before placing it in the model directory. `/api/models` lists which artifacts the running service found.

If this Blueprint already exists, Render does not prompt for new `sync: false` variables when it is updated. Add the variables above manually in the service's Environment page, then choose **Save, rebuild, and deploy**. Add the public frontend origin to `ALLOWED_ORIGINS` as a comma-separated value.

## Frontend

The frontend uses the backend URL hardcoded in `Frontend/src/api/client.js`; it does not depend on environment variables. The Render Blueprint includes a static frontend service named `lumina-xai-frontend` and allows its origin plus the existing public frontend origin (`https://final-year-project-x402.onrender.com`) through backend CORS. Existing public frontend: https://final-year-project-x402.onrender.com.

## Resource notes

The backend keeps only the currently selected model in memory and switches models on demand. TensorFlow still needs substantial memory for startup and inference. Render's Free web service has 512 MB RAM and can spin down after 15 minutes without traffic; check current Render limits before choosing a plan. If the service restarts during model loading or inference, use a larger plan. The current implementation uses TensorFlow to preserve Grad-CAM.
