# adni-nnunet-segmentation

> 3D brain segmentation of the ADNI dataset using **nnU-Net v2**, with downstream volumetric comparison across **AD vs MCI vs CN** groups.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![nnUNetv2](https://img.shields.io/badge/nnU--Net-v2-1f4e79.svg)](https://github.com/MIC-DKFZ/nnUNet)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

This project takes ADNI MPRAGE T1-weighted volumes, segments 10 cortical and subcortical ROIs in **native 3D** (no slice-by-slice), and runs statistical comparisons of regional brain volumes across the three diagnostic groups (Alzheimer's Disease, Mild Cognitive Impairment, Cognitively Normal).

## Repo layout

```
adni-nnunet-segmentation/
├── adni_nnunet/              ← Python package (the actual code)
│   ├── convert.py            ← DICOM → NIfTI
│   ├── preprocess.py         ← N4, reorient, isotropic, skull-strip, MNI register
│   ├── labels.py             ← SynthSeg pseudo-label generation
│   ├── dataset.py            ← Build nnU-Net Dataset501_ADNI
│   ├── volumes.py            ← Per-ROI volumetry from predictions
│   ├── stats.py              ← ANOVA / Kruskal, Tukey HSD, plots
│   └── cli.py                ← Single CLI: `adni-nnunet <command>`
├── notebooks/
│   └── ADNI_nnUNet_Pipeline.ipynb   ← ONE end-to-end Kaggle GPU notebook
├── configs/
│   └── label_map.yaml        ← ROI definitions in one place
├── docs/                     ← Step-by-step guides
│   ├── 01_adni_download.md
│   ├── 02_local_preprocessing.md
│   ├── 03_kaggle_setup.md
│   ├── 04_github_push.md
│   └── 05_filling_the_report.md
├── report/
│   └── ADNI_nnUNet_Report.docx
├── requirements.txt
├── pyproject.toml            ← `pip install -e .` makes the CLI available
├── Makefile                  ← shortcuts: `make preprocess`, `make stats`, …
├── .gitignore                ← excludes ADNI data, models, env
└── LICENSE
```

## ⚠️ Data policy (read this first)

ADNI's Data Use Agreement **forbids redistributing the scans**. Therefore:

- **Code lives on GitHub** (this repo, public)
- **Data lives on Kaggle as a private dataset** (only you can see it)
- The `.gitignore` file blocks `data/`, `nnUNet_raw/`, `nnUNet_preprocessed/`, `nnUNet_results/`, and `*.nii.gz` so you can't accidentally commit ADNI files

## End-to-end flow

```
[Local machine]                        [Kaggle GPU]
─────────────────                      ───────────────
ADNI download from IDA
        │
        ▼
adni-nnunet convert     ──┐
        │                  │
        ▼                  │
adni-nnunet preprocess     │  one-time, on your laptop
        │                  │  (~3-5h CPU for ~30 scans)
        ▼                  │
adni-nnunet labels        ─┘
        │
        ▼
Zip preprocessed + labels    ─►  Upload as Kaggle Dataset 'adni-preprocessed'
                                                │
                                                ▼
                                  notebooks/ADNI_nnUNet_Pipeline.ipynb
                                                │
                                                ▼
                                  - Build Dataset501_ADNI
                                  - nnUNetv2_plan_and_preprocess
                                  - Train 3d_fullres (100 epochs, ~3-4h)
                                  - Predict on test set
                                  - Compute volumes
                                  - Run stats + plots
                                                │
                                                ▼
                                  Download predictions + figures
        │
        ▼
Open report/ADNI_nnUNet_Report.docx
Insert figures, fill placeholders, submit
```

## Quickstart (TL;DR)

```bash
# 1. Clone + install
git clone https://github.com/<your-username>/adni-nnunet-segmentation.git
cd adni-nnunet-segmentation
python -m venv .venv && source .venv/bin/activate
pip install -e .

# 2. Run the local preprocessing pipeline
adni-nnunet convert    --adni-root /path/to/ADNI --out data/nifti --metadata /path/to/ADNIMERGE.csv
adni-nnunet preprocess --manifest data/nifti/manifest.csv --out data/preprocessed --mni MNI152_T1_1mm_brain.nii.gz
adni-nnunet labels     --manifest data/preprocessed/manifest_preprocessed.csv --out data/labels

# 3. Zip and upload to Kaggle (see docs/03_kaggle_setup.md)
zip -r adni-preprocessed.zip data/preprocessed data/labels

# 4. On Kaggle: open notebooks/ADNI_nnUNet_Pipeline.ipynb, attach the dataset, run all
```

## Documentation

Detailed step-by-step guides — read these in order:

1. [`docs/01_adni_download.md`](docs/01_adni_download.md) — getting the data from IDA
2. [`docs/02_local_preprocessing.md`](docs/02_local_preprocessing.md) — running the local pipeline
3. [`docs/03_kaggle_setup.md`](docs/03_kaggle_setup.md) — uploading data + running the notebook
4. [`docs/04_github_push.md`](docs/04_github_push.md) — pushing this repo to GitHub
5. [`docs/05_filling_the_report.md`](docs/05_filling_the_report.md) — finishing the Word report

## Citation / honesty notes

- **Pseudo-labels** are generated by SynthSeg (Billot et al., MedIA 2023). They are not manual annotations; the trained model can only approximate the silver standard.
- **Reduced training schedule** (100 epochs, single fold) is used to fit within Kaggle's GPU session limit. Stated explicitly in the report's Methods and Limitations sections.
- **ADNI** acknowledgement statement is in the report (required by ADNI policy).

## License

Code: MIT (see [LICENSE](LICENSE)). Data: governed by the ADNI Data Use Agreement.
