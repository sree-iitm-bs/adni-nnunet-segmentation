"""
adni_nnunet.volumes
-------------------
Extract per-ROI volumes (mm^3) from predicted segmentations and
normalise by intracranial volume (ICV).
"""
from __future__ import annotations

from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
from tqdm import tqdm

from . import load_label_map


def voxel_volume_mm3(nii_img) -> float:
    sx, sy, sz = nii_img.header.get_zooms()[:3]
    return float(sx * sy * sz)


def volumes_one(seg_path: Path, label_names: dict[str, int]) -> dict[str, float]:
    img = nib.load(str(seg_path))
    data = np.asarray(img.dataobj).astype(np.int16)
    vox = voxel_volume_mm3(img)
    out: dict[str, float] = {}
    for name, lid in label_names.items():
        if name == "background":
            continue
        out[f"{name}_mm3"] = float((data == lid).sum()) * vox
    out["ICV_mm3"] = float((data > 0).sum()) * vox
    return out


def extract_volumes(
    predictions_dir: Path,
    split_metadata: Path,
    out_csv: Path,
) -> Path:
    cfg = load_label_map()
    label_names = cfg["labels"]

    meta = pd.read_csv(split_metadata).set_index("subject_id")

    rows: list[dict] = []
    for seg in tqdm(sorted(predictions_dir.glob("ADNI_*.nii.gz")),
                    desc="Volumes"):
        sid = seg.stem.replace(".nii", "").replace("ADNI_", "")
        if sid not in meta.index:
            print(f"  skip (no metadata): {sid}")
            continue
        rec = {"subject_id": sid, "diagnosis": meta.loc[sid, "diagnosis"]}
        rec.update(volumes_one(seg, label_names))
        rows.append(rec)

    df = pd.DataFrame(rows)
    # ICV-normalised columns (× 1000 for readability)
    for name in label_names:
        if name == "background":
            continue
        df[f"{name}_norm"] = (df[f"{name}_mm3"] / df["ICV_mm3"]) * 1000.0

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    print(f"\nWrote {len(df)} rows to {out_csv}")
    if not df.empty:
        print(df.groupby("diagnosis").size().to_string())
    return out_csv
