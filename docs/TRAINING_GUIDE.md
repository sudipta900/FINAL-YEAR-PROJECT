# Training guide

1. Install `ML/requirements.txt` in a dedicated environment. A GPU is optional; Google Colab is recommended for acceleration.
2. Authenticate to Kaggle without placing credentials in the repository. KaggleHub uses the Kaggle API credentials available to the current user.
3. Run `python ML/download_dataset.py`. Use `--data-dir PATH` for an existing dataset and `--audit-only` to audit without downloading. The canonical layout must contain `train`, `val`, and `test`, each with `NORMAL` and `PNEUMONIA` folders. The script validates readable images, counts classes, and stops if identical files appear across splits.
4. Run `python ML/train.py --epochs 10`; add `--fine-tune` for the optional low-rate final-layer stage. `--batch-size` can be set to 16 or 32. Training-only random augmentation and balanced class weights are applied.
5. Run `python ML/evaluate.py` to evaluate only on the original test split. Metrics are calculated from model outputs; no metric is filled in manually.
6. The notebook `ML/train_colab.ipynb` has independent Colab cells and downloads model artifacts. Copy model and metadata files into `Backend/models/`.

The backend expects one sigmoid output, 224 × 224 × 3 input, and the exact mapping `['NORMAL', 'PNEUMONIA']`. No model is included before training. Inspect data provenance and duplicates; do not merge test data into training or validation.
