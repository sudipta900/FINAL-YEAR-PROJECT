"""Fetch and audit Kaggle's Chest X-Ray Images (Pneumonia) dataset."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, UnidentifiedImageError

DATASET = "paultimothymooney/chest-xray-pneumonia"
ROOT = Path(__file__).resolve().parents[1] / "Dataset"
SPLITS = ("train", "val", "test")
CLASSES = ("NORMAL", "PNEUMONIA")

def locate(root: Path) -> Path | None:
    for candidate in (root, root / "chest-xray-pneumonia" / "chest_xray", root / "chest_xray"):
        if all((candidate / split / cls).is_dir() for split in SPLITS for cls in CLASSES): return candidate
    for candidate in root.rglob("train") if root.exists() else []:
        parent = candidate.parent
        if all((parent / split / cls).is_dir() for split in SPLITS for cls in CLASSES): return parent
    return None

def audit(root: Path):
    counts, bad, hashes, duplicates = {}, [], {}, []
    split_hashes = {}
    for split in SPLITS:
        split_hashes[split] = set()
        counts[split] = {}
        for cls in CLASSES:
            files = [p for p in (root / split / cls).rglob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
            counts[split][cls] = len(files)
            for p in files:
                try:
                    with Image.open(p) as image: image.verify()
                    digest = hashlib.sha256(p.read_bytes()).hexdigest()
                    if digest in hashes and hashes[digest][0] != split: duplicates.append({"file": str(p), "duplicate_of": hashes[digest][1]})
                    else: hashes[digest] = (split, str(p))
                    split_hashes[split].add(digest)
                except (OSError, UnidentifiedImageError): bad.append(str(p))
    if not all(sum(counts[s].values()) for s in SPLITS): raise ValueError(f"One or more splits are empty: {counts}")
    if duplicates: raise ValueError(f"Duplicate images across splits detected ({len(duplicates)}). Inspect before training.")
    report = {"dataset": DATASET, "root": str(root), "counts": counts, "corrupted_images": bad, "cross_split_duplicates": duplicates}
    print(json.dumps(report, indent=2))
    return report

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=ROOT)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    root = locate(args.data_dir)
    if root is None and not args.audit_only:
        try:
            import kagglehub
        except ImportError as e: raise SystemExit("Install ML/requirements.txt (kagglehub) first.") from e
        downloaded = Path(kagglehub.dataset_download(DATASET))
        root = locate(downloaded)
    if root is None: raise SystemExit("Dataset not found. Authenticate with Kaggle, download dataset, then rerun.")
    audit(root)

if __name__ == "__main__": main()
