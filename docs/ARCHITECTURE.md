# Architecture

The Vite React frontend calls a FastAPI service over HTTP. `Frontend/src/api/client.js` centralizes API access and reads `VITE_API_BASE_URL`. The backend validates content and size, decodes with Pillow, converts to RGB, resizes to 224 × 224, and applies MobileNetV2 preprocessing once. No uploaded image is written to disk.

The Keras model returns a single sigmoid score interpreted as P(PNEUMONIA); NORMAL is 1 minus that score. Class mapping is fixed as index 0 NORMAL and index 1 PNEUMONIA. Grad-CAM gradients target the predicted class score and the last convolution layer. The API returns model attention images, which are not confirmed disease locations.

Dataset flow: KaggleHub download or existing dataset → structural/image/duplicate audit → train-only augmentation and class weights → checkpointed training → untouched test evaluation → model metadata and metrics consumed by API. Artifacts and dataset images are excluded from Git.

## Runtime endpoints

- `GET /health`: service and model availability.
- `GET /api/model-info`, `GET /api/metrics`: model details and actual evaluation results (or unavailable status).
- `POST /api/predict`, `POST /api/explain`: in-memory image inference and explanation.

## Trust and privacy boundaries

The backend does not retain uploads or log image bytes. The browser retains its local preview URL for the current session. CORS is an origin allowlist. This academic prototype is not clinically validated or suitable for diagnosis.
