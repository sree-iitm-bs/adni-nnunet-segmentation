"""
adni_nnunet.labels
------------------
Pseudo-label generation with SynthSeg. Reads SynthSeg/FreeSurfer label IDs
and remaps them to the contiguous label set defined in configs/label_map.yaml.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import nibabel as nib
import numpy as np
import pandas as pd
from tqdm import tqdm

from . import load_label_map


def run_synthseg(src: Path, dst: Path, threads: int = 4) -> bool:
    """Call SynthSeg CLI; fall back to pure-python SynthSeg if binary missing."""
    try:
        subprocess.run(
            ["mri_synthseg", "--i", str(src), "--o", str(dst),
             "--cpu", "--threads", str(threads)],
            check=True, capture_output=True,
        )
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    try:
        from SynthSeg.predict_synthseg import predict  # type: ignore
        predict(
            path_images=str(src),
            path_segmentations=str(dst),
            threads=threads,
        )
        return True
    except Exception as e:
        print(f"SynthSeg failed for {src.name}: {e}", file=sys.stderr)
        return False


def remap_labels(seg_path: Path, dst: Path, mapping: dict[int, int]) -> None:
    img = nib.load(str(seg_path))
    data = np.asarray(img.dataobj).astype(np.int16)
    out = np.zeros_like(data, dtype=np.uint8)
    for src_id, dst_id in mapping.items():
        out[data == int(src_id)] = int(dst_id)
    nib.save(nib.Nifti1Image(out, img.affine, img.header), str(dst))


def generate_labels(manifest: Path, out_dir: Path) -> Path:
    cfg = load_label_map()
    mapping = {int(k): int(v) for k, v in cfg["synthseg_to_ours"].items()}

    df = pd.read_csv(manifest)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for _, r in tqdm(df.iterrows(), total=len(df), desc="SynthSeg"):
        src = Path(r["preprocessed_path"])
        raw = out_dir / f"{r['subject_id']}_synthseg_raw.nii.gz"
        final = out_dir / f"{r['subject_id']}_label.nii.gz"
        if not run_synthseg(src, raw):
            continue
        remap_labels(raw, final, mapping)
        raw.unlink(missing_ok=True)
        rows.append({**r, "label_path": str(final.resolve())})

    manifest_out = out_dir / "manifest_with_labels.csv"
    pd.DataFrame(rows).to_csv(manifest_out, index=False)
    print(f"Labels manifest: {manifest_out}")
    return manifest_out
