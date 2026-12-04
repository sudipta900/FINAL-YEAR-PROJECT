# Render memory investigation

## Finding

The Render OOM root cause is **not confirmed**. This workspace has no connected Render account/MCP session, runtime logs, service events, or Render RAM time series, so exit code 137, restart timing, and the peak that crossed 512 MB cannot be verified.

Observed in the repository:

- The old Render build command ran `download_model.py` with `REQUIRE_ALL_MODELS=true`. That script fetched four pneumonia artifacts. It streamed downloads to disk in 1 MiB blocks, so this increases build work and disk use; it does not by itself establish a runtime RAM spike.
- FastAPI lifespan loaded the default Keras model before serving. `load_artifacts` imports TensorFlow. The process therefore paid the TensorFlow runtime and model memory cost at startup.
- Grad-CAM created temporary Keras Functional models for the prefix and feature/classifier graph on every explanation request. These shared layer weights; they were not four duplicate trained model instances, but their graph construction adds transient work.
- Only one selected pneumonia model was retained in `app.state.models`; model switching cleared the dictionary and called `clear_session`. Thus simultaneous retention of all four models is not supported by the observed code path.
- Uvicorn had no explicit worker count in the Blueprint. The new command pins it to one worker and does not use reload mode.
- Downloads were streamed and SHA-256 checked. No evidence showed full checkpoint downloads buffered in RAM.
- The configured production requirements included TensorFlow CPU but no PyTorch/CUDA, matplotlib, or notebook dependencies.
- Grad-CAM was run on every existing prediction request; the API supports optional Grad-CAM and serializes model execution to protect memory. Requests wait in a bounded queue (up to three waiting); overflow or a 120-second queue timeout returns HTTP 503.

## Likely contributors (not proven)

TensorFlow CPU initialization plus its loaded model and per-request gradient graph are the strongest runtime memory candidates. Multiple Uvicorn workers would multiply that baseline if the service configuration overrode the old command. The old four-artifact download step is a build-stage cost and is not evidence that four inference models were resident at runtime.

The supplied MRI PyTorch environment measured 587–649 MiB process RSS on Windows during model inference (four demo images and 20 repeats; see `MEMORY_BENCHMARK.md`). This is not a Render measurement and cannot be translated directly to Linux cgroup usage, but it shows the current PyTorch implementation is not an acceptable proof of a 512 MB deployment. Do not add it to the same Render process and claim the limit is met.

## Render evidence needed to confirm

In the Render Dashboard, open the API service and:

1. Select the failed deploy under **Events/Deploys**, open its build and runtime logs, and export lines around the failure. Search for `137`, `OOM`, `memory`, `Killed`, startup, and prediction timestamps.
2. Open **Metrics** and capture RAM alongside request count for the same time window. Note whether the peak occurs during build, process startup, first prediction, Grad-CAM, or repeated traffic.
3. Open **Events** and record restart/deploy timestamps and exit reasons.
4. Share the service log excerpt and RAM graph with this report. Redact environment variable values, tokens, and signed artifact URLs.

Render's troubleshooting guide explicitly recommends correlating service logs, metrics, and event history before identifying the cause: https://render.com/docs/troubleshooting-deploys.
