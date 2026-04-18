"""
adni_nnunet.dataset
-------------------
Arrange images + pseudo-labels into the rigid folder layout nnU-Net v2 expects
and write the dataset.json.

Produces:
    $nnUNet_raw/Dataset<ID>_ADNI/
        imagesTr/   (training images, _0000 channel suffix)
        labelsTr/
        imagesTs/   (held-out test images)
        dataset.json
        split_metadata.csv
"""
from __future__ import annotations

import json
import os
import random
import shutil
from pathlib import Path

import pandas as pd

from . import load_label_map


def build_nnunet_dataset(
    manifest: Path,
    dataset_id: int = 501,
    dataset_name: str = "ADNI",
    test_frac: float = 0.30,
    seed: int = 42,
    nnunet_raw: Path | None = None,
) -> Path:
    cfg = load_label_map()
    label_names = cfg["labels"]

    if nnunet_raw is None:
        nnunet_raw_env = os.environ.get("nnUNet_raw")
        if not nnunet_raw_env:
            raise SystemExit("Set $nnUNet_raw (see docs/02_local_preprocessing.md)")
        nnunet_raw = Path(nnunet_raw_env)

    ds_dir = nnunet_raw / f"Dataset{dataset_id:03d}_{dataset_name}"
    (ds_dir / "imagesTr").mkdir(parents=True, exist_ok=True)
    (ds_dir / "labelsTr").mkdir(parents=True, exist_ok=True)
    (ds_dir / "imagesTs").mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(manifest)
    rng = random.Random(seed)

    train_rows: list = []
    test_rows: list = []

    # Stratified split per diagnosis
    for dx, grp in df.groupby("diagnosis"):
        ids = grp["subject_id"].tolist()
        rng.shuffle(ids)
        n_test = max(1, int(round(len(ids) * test_frac)))
        test_ids = set(ids[:n_test])
        for sid in ids:
            row = grp[grp["subject_id"] == sid].iloc[0]
            (test_rows if sid in test_ids else train_rows).append(row)

    for row in train_rows:
        sid = row["subject_id"]
        shutil.copy(row["preprocessed_path"],
                    ds_dir / "imagesTr" / f"ADNI_{sid}_0000.nii.gz")
        shutil.copy(row["label_path"],
                    ds_dir / "labelsTr" / f"ADNI_{sid}.nii.gz")
    for row in test_rows:
        sid = row["subject_id"]
        shutil.copy(row["preprocessed_path"],
                    ds_dir / "imagesTs" / f"ADNI_{sid}_0000.nii.gz")

    dataset_json = {
        "channel_names": {"0": "T1"},
        "labels": label_names,
        "numTraining": len(train_rows),
        "file_ending": ".nii.gz",
        "name": dataset_name,
        "description": "ADNI MPRAGE T1 with SynthSeg pseudo-labels (10 ROIs)",
        "reference": "ADNI database",
        "licence": "ADNI Data Use Agreement",
        "release": "0.1",
    }
    with open(ds_dir / "dataset.json", "w") as f:
        json.dump(dataset_json, f, indent=2)

    meta = []
    for split_name, rows in [("train", train_rows), ("test", test_rows)]:
        for row in rows:
            meta.append({
                "subject_id": row["subject_id"],
                "diagnosis": row["diagnosis"],
                "split": split_name,
            })
    pd.DataFrame(meta).to_csv(ds_dir / "split_metadata.csv", index=False)

    print(f"Dataset written: {ds_dir}")
    print(f"  train: {len(train_rows)}  test: {len(test_rows)}")
    print("\nNext steps:")
    print(f"  nnUNetv2_plan_and_preprocess -d {dataset_id} --verify_dataset_integrity")
    print(f"  nnUNetv2_train {dataset_id} 3d_fullres 0")
    return ds_dir
