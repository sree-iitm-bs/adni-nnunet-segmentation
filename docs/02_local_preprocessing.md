# Step 2 — Local preprocessing

This runs entirely on your laptop (CPU is fine; takes 3–5 hours for 30 scans). The goal is to produce **harmonised, brain-only, MNI-aligned NIfTI volumes** plus pseudo-labels, ready to upload to Kaggle.

## Prerequisites

```bash
git clone https://github.com/<your-username>/adni-nnunet-segmentation.git
cd adni-nnunet-segmentation
python -m venv .venv && source .venv/bin/activate
pip install -e .
sudo apt install -y dcm2niix          # only needed if you downloaded DICOM
```

Then export the nnU-Net paths so the package knows where to put the dataset later:

```bash
export nnUNet_raw="$(pwd)/nnUNet_raw"
export nnUNet_preprocessed="$(pwd)/nnUNet_preprocessed"
export nnUNet_results="$(pwd)/nnUNet_results"
mkdir -p $nnUNet_raw $nnUNet_preprocessed $nnUNet_results
```

(Add those `export` lines to `~/.bashrc` so they survive new shells.)

## Download the MNI152 template (one-off)

```bash
wget https://fsl.fmrib.ox.ac.uk/fsl/data/standard/MNI152_T1_1mm_brain.nii.gz
```

## Run the pipeline

Use the `Makefile` for ergonomics:

```bash
# DICOM -> NIfTI (skip if you downloaded NIfTI)
make convert ADNI_ROOT=~/adni-data/ADNI METADATA=~/adni-data/ADNIMERGE.csv

# Preprocess: ~5–10 min/scan on a laptop CPU
make preprocess MNI=./MNI152_T1_1mm_brain.nii.gz

# Pseudo-labels with SynthSeg: ~3–5 min/scan
make labels
```

Or call the CLI directly:

```bash
adni-nnunet convert     --adni-root ~/adni-data/ADNI \
                        --out data/nifti \
                        --metadata ~/adni-data/ADNIMERGE.csv

adni-nnunet preprocess  --manifest data/nifti/manifest.csv \
                        --out data/preprocessed \
                        --mni MNI152_T1_1mm_brain.nii.gz

adni-nnunet labels      --manifest data/preprocessed/manifest_preprocessed.csv \
                        --out data/labels
```

## Verify

After all three steps you should have:

```
data/
├── nifti/
│   ├── manifest.csv
│   ├── AD/  MCI/  CN/         <- raw NIfTI
├── preprocessed/
│   ├── manifest_preprocessed.csv
│   ├── AD/  MCI/  CN/         <- *_mni.nii.gz brain-extracted, MNI-registered
└── labels/
    ├── manifest_with_labels.csv
    └── *_label.nii.gz         <- 10-ROI segmentation maps
```

Quickly sanity-check one volume:

```python
import nibabel as nib, matplotlib.pyplot as plt
img = nib.load('data/preprocessed/AD/<some>_mni.nii.gz').get_fdata()
seg = nib.load('data/labels/<same-id>_label.nii.gz').get_fdata()
plt.subplot(1,2,1); plt.imshow(img[:,:,img.shape[2]//2].T, cmap='gray', origin='lower')
plt.subplot(1,2,2); plt.imshow(seg[:,:,seg.shape[2]//2].T, cmap='tab10', origin='lower')
plt.show()
```

If the segmentation looks anatomically sensible (hippocampus where it should be, ventricles in the middle), you're golden. Move on to Kaggle.

## Common errors

| Error | Fix |
|------|-----|
| `dcm2niix: command not found` | `sudo apt install dcm2niix` (or `pip install dcm2niix`) |
| `MNI template missing` | Make sure `MNI152_T1_1mm_brain.nii.gz` is in the path you passed to `--mni` |
| `mri_synthstrip not found` | Falls back to ANTs `get_mask` automatically — fine for class projects |
| `mri_synthseg not found` | Same — falls back to pip-installed SynthSeg. If both fail, install with `pip install git+https://github.com/BBillot/SynthSeg.git` |
| Preprocessing takes forever | Lower `--max-per-class 5` in the convert step to debug end-to-end first |
