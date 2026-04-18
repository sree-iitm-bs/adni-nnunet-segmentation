# Step 3 — Kaggle: dataset upload + training notebook

## A. Create the private Kaggle Dataset

This holds the **preprocessed** volumes + labels. Never make it public — that violates ADNI's Data Use Agreement.

1. On your laptop, zip the local outputs:
   ```bash
   cd adni-nnunet-segmentation
   zip -r adni-preprocessed.zip data/preprocessed data/labels
   ```
2. In the Kaggle web UI: **Datasets → + New Dataset**.
3. Give it the title **`adni-preprocessed`** (must match `KAGGLE_DATASET_NAME` in the notebook).
4. **Visibility = Private** ← extremely important.
5. Drop the zip in. Wait for Kaggle to extract.
6. After upload finishes, your dataset URL is `https://www.kaggle.com/datasets/<your-handle>/adni-preprocessed`.

## B. Create the notebook

1. **+ New Notebook** (Code → Notebook).
2. **File → Import Notebook → From File** and upload `notebooks/ADNI_nnUNet_Pipeline.ipynb` from this repo. (Alternatively, copy-paste cells.)
3. Right sidebar:
   - **Accelerator**: GPU T4 ×1 (or P100 / L4 — any single GPU works)
   - **Internet**: ON (needed to clone GitHub + pip install)
   - **Add data → Datasets → adni-preprocessed**
4. In the first cell of the notebook, edit:
   ```python
   GITHUB_USER = 'your-actual-username'
   KAGGLE_DATASET_NAME = 'adni-preprocessed'
   ```
5. **Save Version → Save & Run All (Commit)**. This runs the entire notebook unattended (you can close the browser).

## C. Time budget

| Cell | Time on T4 |
|------|-----------|
| Clone + install | ~3 min |
| Stage data + build dataset | ~2 min |
| Plan & preprocess | ~10 min (~30 vols) |
| Train (100 epochs) | **~3-4 hours** ← bulk |
| Predict | ~10 min |
| Volumes + stats + plots | ~1 min |
| **Total** | **~4 hours** |

Kaggle session limit is 9 hours — plenty of headroom. If you bumped `NUM_EPOCHS` higher and time out, re-run just the training cell with `--c` appended to resume from checkpoint.

## D. After it finishes

In the notebook output panel on the right, download:

- `predictions.zip` — segmentation predictions
- `figures.zip` — box plots + heatmap
- `volumes.csv` — per-subject ROI volumes
- `checkpoint_final.pth` — trained model
- `sample_segmentation.png` — qualitative figure for the report

Put these into your local clone of the repo so you can finish the report and (optionally) commit a `results/` folder later.

## E. Fixing the manifest path issue (if you hit it)

The local pipeline writes absolute paths inside the manifest CSV (e.g., `/home/you/adni-nnunet-segmentation/data/preprocessed/AD/...`). On Kaggle these paths obviously don't exist, so the notebook patches them in the "Stage preprocessed data" cell (`fixed = WORK / 'manifest_with_labels_fixed.csv'`).

If your local layout differs (e.g., you put `preprocessed/` and `labels/` somewhere else), edit that cell to point at the right relative location.
