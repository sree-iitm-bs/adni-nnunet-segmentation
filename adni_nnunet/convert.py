"""
adni_nnunet.convert
-------------------
DICOM -> NIfTI conversion for ADNI IDA downloads, with AD/MCI/CN labelling.

ADNI download structure:
    ADNI/
        <SubjectID>/
            <Description>/
                <Date>/
                    <SeriesUID>/
                        *.dcm
"""
from __future__ import annotations

import csv
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

import pandas as pd

MPRAGE_RE = re.compile(r"(MPRAGE|MP-RAGE|MP_RAGE|T1)", re.IGNORECASE)


def find_dicom_series(adni_root: Path) -> Iterable[tuple[str, Path]]:
    """Yield (subject_id, series_dir) for every MPRAGE-like series."""
    for subject_dir in sorted(adni_root.iterdir()):
        if not subject_dir.is_dir():
            continue
        sid = subject_dir.name
        for desc_dir in subject_dir.iterdir():
            if not (desc_dir.is_dir() and MPRAGE_RE.search(desc_dir.name)):
                continue
            for date_dir in desc_dir.iterdir():
                if not date_dir.is_dir():
                    continue
                for series_dir in date_dir.iterdir():
                    if series_dir.is_dir() and any(series_dir.glob("*.dcm")):
                        yield sid, series_dir


def dcm2niix(series_dir: Path, out_dir: Path, basename: str) -> Path | None:
    """Run dcm2niix on a single series. Returns produced .nii.gz path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["dcm2niix", "-z", "y", "-f", basename, "-o", str(out_dir), str(series_dir)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"dcm2niix failed: {res.stderr.strip()[:200]}", file=sys.stderr)
        return None
    produced = sorted(out_dir.glob(f"{basename}*.nii.gz"))
    return produced[0] if produced else None


def load_diagnosis_map(metadata_csv: Path | None) -> dict[str, str]:
    """Build {subject_id: diagnosis} from ADNIMERGE.csv."""
    if metadata_csv is None or not Path(metadata_csv).exists():
        print("(no metadata CSV — diagnoses will be 'UNKNOWN')")
        return {}
    df = pd.read_csv(metadata_csv, low_memory=False)
    dx_col = "DX_bl" if "DX_bl" in df.columns else ("DX" if "DX" in df.columns else None)
    if dx_col is None:
        print("!! no DX_bl / DX column in metadata", file=sys.stderr)
        return {}
    df = df[["PTID", dx_col]].dropna().drop_duplicates(subset="PTID")
    mapping: dict[str, str] = {}
    for _, row in df.iterrows():
        dx = str(row[dx_col]).upper()
        if dx == "AD" or "DEMENTIA" in dx:
            mapping[row["PTID"]] = "AD"
        elif "MCI" in dx:
            mapping[row["PTID"]] = "MCI"
        elif "CN" in dx or "NORMAL" in dx:
            mapping[row["PTID"]] = "CN"
        else:
            mapping[row["PTID"]] = "UNKNOWN"
    print(f"Loaded diagnoses for {len(mapping)} subjects")
    return mapping


def convert_all(
    adni_root: Path,
    out_dir: Path,
    metadata_csv: Path | None = None,
    max_per_class: int = 10,
) -> Path:
    """
    Convert all MPRAGE series under `adni_root`. Returns path to manifest.csv.
    """
    if not shutil.which("dcm2niix"):
        raise RuntimeError("dcm2niix not found in PATH. `sudo apt install dcm2niix`.")

    dx_map = load_diagnosis_map(metadata_csv)
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest: list[dict] = []
    counts: dict[str, int] = {"AD": 0, "MCI": 0, "CN": 0, "UNKNOWN": 0}

    for sid, series_dir in find_dicom_series(adni_root):
        dx = dx_map.get(sid, "UNKNOWN")
        if counts.get(dx, 0) >= max_per_class:
            continue

        basename = f"{sid}_T1"
        dx_dir = out_dir / dx
        nii = dcm2niix(series_dir, dx_dir, basename)
        if nii is None:
            continue

        counts[dx] = counts.get(dx, 0) + 1
        manifest.append({
            "subject_id": sid,
            "diagnosis": dx,
            "nifti_path": str(nii.resolve()),
            "source_series": str(series_dir.resolve()),
        })
        print(f"  -> {dx}: {sid} ({counts[dx]}/{max_per_class})")

    manifest_path = out_dir / "manifest.csv"
    with open(manifest_path, "w", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["subject_id", "diagnosis", "nifti_path", "source_series"]
        )
        w.writeheader()
        w.writerows(manifest)

    print("\n==== Conversion summary ====")
    for k, v in counts.items():
        print(f"  {k:8s}: {v}")
    print(f"Manifest: {manifest_path}")
    return manifest_path
