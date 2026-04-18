# Step 1 — Downloading ADNI

## Account

If you already have an ADNI/IDA account, skip to "Filtering". If not — note that approval typically takes 1–2 weeks, which won't fit a Monday deadline. You'd need to use OASIS-3 or IXI as a substitute (`docs/` doesn't cover those, but the rest of the pipeline works on any T1 NIfTI).

## Filtering in IDA

1. Sign in at https://ida.loni.usc.edu/
2. Top menu → **Search** → **Advanced Image Search (beta)**
3. Apply filters:
   - **Project**: ADNI
   - **Modality**: MRI
   - **Image Description** contains: `MPRAGE`
   - **Visit**: Screening (or Baseline)
   - **Field Strength**: 3.0 (recommended — more consistent than 1.5T)
4. **Subjects** filter → set Research Group to one of CN / MCI / AD, run search, add ~10 to a Collection. Repeat for each group. Aim for at least 10 per class (30 total). 15 per class is better if download time permits.

## Save the collection

In **Data Collections**, name your collection (e.g., `ADNI_MPRAGE_30subj`).

## Download

1. From the collection page, click **Download** → choose **NIfTI** (preferred) or **DICOM**.
   - **NIfTI**: skips the conversion step entirely — recommended.
   - **DICOM**: needs the `adni-nnunet convert` step.
2. The downloader is a Java applet or a CSV-of-URLs. Both work; the URL list is faster.
3. Approximate sizes: ~50 MB per MPRAGE, so 30 subjects ≈ 1.5 GB.

## Also grab ADNIMERGE

Diagnoses are not in the IDA image metadata — they live in **Study Data → Subject Characteristics → ADNIMERGE.csv**. Download this once. The `convert` step uses it to label scans as AD / MCI / CN.

## Where to put the files

After download, your local layout should look like:

```
~/adni-data/
├── ADNI/                       <- the unzipped collection
│   ├── 002_S_0413/
│   │   └── MPRAGE/...
│   └── ...
└── ADNIMERGE.csv
```

Then in `Makefile` set:
```
ADNI_ROOT = ~/adni-data/ADNI
METADATA  = ~/adni-data/ADNIMERGE.csv
```

## If you grabbed NIfTI instead of DICOM

Skip `adni-nnunet convert`. Build the manifest manually with this snippet:

```python
import pandas as pd, glob
rows = []
for f in glob.glob('~/adni-data/ADNI/**/*.nii.gz', recursive=True):
    sid = f.split('/ADNI/')[1].split('/')[0]
    rows.append({'subject_id': sid, 'diagnosis': 'UNKNOWN', 'nifti_path': f})
df = pd.DataFrame(rows)
# Then merge in ADNIMERGE diagnoses
adni = pd.read_csv('~/adni-data/ADNIMERGE.csv', low_memory=False)
dx = adni[['PTID','DX_bl']].drop_duplicates('PTID').rename(
    columns={'PTID':'subject_id','DX_bl':'diagnosis'})
df = df.drop(columns='diagnosis').merge(dx, on='subject_id', how='left')
df.to_csv('data/nifti/manifest.csv', index=False)
```
