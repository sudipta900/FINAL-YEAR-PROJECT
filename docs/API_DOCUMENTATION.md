# API documentation

Interactive OpenAPI UI is served at `/docs` and schema at `/openapi.json`.

| Method | Path | Result |
|---|---|---|
| GET | `/` | Service name and docs link |
| GET | `/health` | `status`, `model_loaded`, `model_version` |
| GET | `/api/model-info` | Architecture, input shape, classes, availability and metadata |
| GET | `/api/metrics` | Actual test metrics or `available: false` |
| POST | `/api/predict` | Multipart `file`; prediction, confidence, probabilities, heatmap/overlay Base64, timing and disclaimer |
| POST | `/api/explain` | Multipart `file`; prediction and Grad-CAM explanation |

Accepted uploads: JPEG/PNG only, maximum 10 MiB. Unsupported content type returns 415, unreadable image returns 400, oversized upload returns 413, absent model returns 503. Images are decoded and used in memory; no image payloads are logged.

Binary score mapping: model sigmoid output is P(PNEUMONIA); NORMAL score is `1 - output`. Confidence is the winning model score and is not a clinically validated probability. Heatmap and overlay values are Base64 JPEG strings or null when Grad-CAM is unavailable.

Configure `ALLOWED_ORIGINS` as a comma-separated origin list. Set `MODEL_PATH` only when the model is stored outside `Backend/models/lumina_model.keras`.
