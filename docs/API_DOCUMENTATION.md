# API documentation

Interactive OpenAPI UI is served at `/docs` and schema at `/openapi.json`.

| Method | Path | Result |
|---|---|---|
| GET | `/` | Service name and docs link |
| GET | `/health` | API, disease model and validator availability; process/cgroup memory where available |
| GET | `/api/model-info` | Architecture, input shape, classes, availability and metadata |
| GET | `/api/metrics` | Actual test metrics or `available: false` |
| POST | `/api/predict` | Multipart `file`; prediction, confidence, probabilities, heatmap/overlay Base64, timing and disclaimer |
| POST | `/api/explain` | Multipart `file`; prediction and Grad-CAM explanation |

Accepted uploads: static JPEG, PNG and WebP, maximum 10 MiB, up to 4096×4096/16 MP, and at least the configured minimum dimensions (default 128×128). The backend decodes actual file bytes and does not trust the filename or declared MIME. Corrupt, animated WebP, blank, malformed or too-small images return 400; oversized/dimension-limit files return 413. Unsupported, uncertain or test-mismatched modality returns structured HTTP 422. Missing/invalid validator artifacts return structured HTTP 503 before either disease model, Grad-CAM or report generation. The health response separately reports `validation_available`. Images are decoded and used in memory; image payloads and filenames are not logged.

Binary score mapping: model sigmoid output is P(PNEUMONIA); NORMAL score is `1 - output`. Confidence is the winning model score and is not a clinically validated probability. Heatmap and overlay values are Base64 JPEG strings or null when Grad-CAM is unavailable.

Configure `ALLOWED_ORIGINS` as a comma-separated origin list. Set `MODEL_PATH` only when the model is stored outside `Backend/models/lumina_model.keras`.
