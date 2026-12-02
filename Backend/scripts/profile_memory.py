"""Record RSS around API inference. Run against a locally started backend.

Example: python scripts/profile_memory.py --base-url http://127.0.0.1:8000
The script reports process RSS from psutil and Linux cgroup memory when exposed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

def memory(base_url):
    request = urllib.request.Request(base_url.rstrip("/") + "/health")
    with urllib.request.urlopen(request, timeout=10) as response:
        health = json.load(response)
    return {"rss_bytes": health.get("process_rss_bytes"), "cgroup_bytes": health.get("cgroup_memory_bytes")}


def post_image(base_url, path, disease, model_id="mobilenetv2_98"):
    boundary = "----lumina-memory-profile"
    image = path.read_bytes()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
            "Content-Type: image/jpeg\r\n\r\n").encode() + image
    body += (f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"disease_type\"\r\n\r\n{disease}"
             f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\n{model_id}"
             f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"include_gradcam\"\r\n\r\ntrue"
             f"\r\n--{boundary}--\r\n").encode()
    request = urllib.request.Request(base_url.rstrip("/") + "/predict", data=body, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--pneumonia-image", type=Path)
    parser.add_argument("--mri-image", type=Path)
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[2] / "docs" / "MEMORY_BENCHMARK.json")
    args = parser.parse_args()
    if args.requests < 20:
        parser.error("--requests must be at least 20")
    phases = [{"phase": "profile_start", **memory(args.base_url)}]
    for disease, image in (("pneumonia", args.pneumonia_image), ("mri", args.mri_image)):
        if not image or not image.is_file():
            phases.append({"phase": disease, "status": "skipped: supply an image path"})
            continue
        for i in range(args.requests):
            start = time.perf_counter()
            code = post_image(args.base_url, image, disease)
            phases.append({"phase": f"{disease}_{i+1}", **memory(args.base_url), "status_code": code,
                           "elapsed_ms": round((time.perf_counter()-start)*1000, 2)})
    for disease, image in (("pneumonia", args.pneumonia_image), ("mri", args.mri_image)):
        if image and image.is_file():
            with ThreadPoolExecutor(max_workers=4) as pool:
                codes = list(pool.map(lambda _: post_image(args.base_url, image, disease), range(4)))
            phases.append({"phase": f"{disease}_concurrent_4", **memory(args.base_url), "status_codes": codes})
    if args.pneumonia_image and args.pneumonia_image.is_file() and args.mri_image and args.mri_image.is_file():
        for i in range(20):
            disease, image = (("pneumonia", args.pneumonia_image) if i % 2 == 0 else ("mri", args.mri_image))
            start = time.perf_counter()
            code = post_image(args.base_url, image, disease)
            phases.append({"phase": f"alternating_{i+1}_{disease}", **memory(args.base_url), "status_code": code,
                           "elapsed_ms": round((time.perf_counter()-start)*1000, 2)})
    phases.append({"phase": "profile_end", **memory(args.base_url)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"pid": os.getpid(), "samples": phases}, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "samples": len(phases), "peak_rss_bytes": max((x.get("rss_bytes") or 0 for x in phases), default=0), "peak_cgroup_bytes": max((x.get("cgroup_bytes") or 0 for x in phases), default=0)}, indent=2))


if __name__ == "__main__":
    main()
