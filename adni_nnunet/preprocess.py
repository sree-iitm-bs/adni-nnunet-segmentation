"""
adni_nnunet.preprocess
----------------------
Per-volume preprocessing pipeline:
    1. Reorient to RAS canonical     (nibabel)
    2. Resample to 1 mm isotropic     (SimpleITK, B-spline)
    3. N4 bias-field correction       (ANTsPy)
    4. Skull strip                    (SynthStrip if available, else ANTs mask)
    5. Affine register to MNI152 1mm  (ANTsPy)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import ants
import nibabel as nib
import pandas as pd
import SimpleITK as sitk
from tqdm import tqdm


def reorient_ras(src: Path, dst: Path) -> None:
    img = nib.load(str(src))
    nib.save(nib.as_closest_canonical(img), str(dst))


def resample_iso(src: Path, dst: Path, spacing: float = 1.0) -> None:
    img = sitk.ReadImage(str(src))
    orig_spacing = img.GetSpacing()
    orig_size = img.GetSize()
    new_spacing = [spacing] * 3
    new_size = [
        int(round(osz * ospc / spacing))
        for osz, ospc in zip(orig_size, orig_spacing)
    ]
    rs = sitk.ResampleImageFilter()
    rs.SetOutputSpacing(new_spacing)
    rs.SetSize(new_size)
    rs.SetOutputOrigin(img.GetOrigin())
    rs.SetOutputDirection(img.GetDirection())
    rs.SetInterpolator(sitk.sitkBSpline)
    sitk.WriteImage(rs.Execute(img), str(dst))


def n4_bias(src: Path, dst: Path) -> None:
    img = ants.image_read(str(src))
    corr = ants.n4_bias_field_correction(img)
    ants.image_write(corr, str(dst))


def skull_strip(src: Path, dst: Path) -> None:
    """Prefer SynthStrip (FreeSurfer); else ANTs get_mask."""
    if shutil.which("mri_synthstrip"):
        subprocess.run(
            ["mri_synthstrip", "-i", str(src), "-o", str(dst)], check=True
        )
        return
    img = ants.image_read(str(src))
    mask = ants.get_mask(img)
    ants.image_write(img * mask, str(dst))


def register_mni(moving: Path, template: Path, dst: Path) -> None:
    fixed = ants.image_read(str(template))
    mov = ants.image_read(str(moving))
    reg = ants.registration(fixed=fixed, moving=mov, type_of_transform="Affine")
    ants.image_write(reg["warpedmovout"], str(dst))


def process_one(src: Path, work_dir: Path, mni: Path) -> Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    stem = src.name.replace(".nii.gz", "")
    tmps = [work_dir / f"{stem}_{tag}.nii.gz"
            for tag in ("ras", "iso", "n4", "brain", "mni")]
    reorient_ras(src, tmps[0])
    resample_iso(tmps[0], tmps[1])
    n4_bias(tmps[1], tmps[2])
    skull_strip(tmps[2], tmps[3])
    register_mni(tmps[3], mni, tmps[4])
    for p in tmps[:-1]:
        p.unlink(missing_ok=True)
    return tmps[4]


def preprocess_all(manifest: Path, out_dir: Path, mni_template: Path) -> Path:
    if not mni_template.exists():
        raise FileNotFoundError(
            f"MNI template missing: {mni_template}. "
            "Download from https://fsl.fmrib.ox.ac.uk/fsl/fslwiki/Atlases"
        )
    df = pd.read_csv(manifest)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for _, row in tqdm(df.iterrows(), total=len(df), desc="Preprocessing"):
        src = Path(row["nifti_path"])
        if not src.exists():
            print(f"missing: {src}", file=sys.stderr)
            continue
        try:
            pre = process_one(src, out_dir / row["diagnosis"], mni_template)
            rows.append({**row, "preprocessed_path": str(pre.resolve())})
        except Exception as e:
            print(f"FAILED {row['subject_id']}: {e}", file=sys.stderr)
    manifest_out = out_dir / "manifest_preprocessed.csv"
    pd.DataFrame(rows).to_csv(manifest_out, index=False)
    print(f"Preprocessed manifest: {manifest_out}")
    return manifest_out
