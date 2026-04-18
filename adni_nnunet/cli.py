"""
adni_nnunet.cli
---------------
Single CLI entry point for the whole pipeline. After `pip install -e .`,
the `adni-nnunet` command becomes available.

    adni-nnunet convert       --adni-root <dir> --out <dir> [--metadata <csv>]
    adni-nnunet preprocess    --manifest <csv>  --out <dir> --mni <template.nii.gz>
    adni-nnunet labels        --manifest <csv>  --out <dir>
    adni-nnunet build-dataset --manifest <csv>  [--dataset-id 501]
    adni-nnunet volumes       --predictions <dir> --split-metadata <csv> --out <csv>
    adni-nnunet stats         --volumes <csv>  --out <dir>
"""
from __future__ import annotations

from pathlib import Path

import click

from . import __version__


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "--version", "-V")
def cli():
    """3D ADNI brain segmentation with nnU-Net v2."""


# ------------------------------------------------------------------
@cli.command("convert")
@click.option("--adni-root", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out",       required=True, type=click.Path(path_type=Path))
@click.option("--metadata",  type=click.Path(path_type=Path), default=None)
@click.option("--max-per-class", type=int, default=10)
def _convert(adni_root, out, metadata, max_per_class):
    """ADNI DICOM → NIfTI."""
    from .convert import convert_all
    convert_all(adni_root, out, metadata, max_per_class)


# ------------------------------------------------------------------
@cli.command("preprocess")
@click.option("--manifest", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out",      required=True, type=click.Path(path_type=Path))
@click.option("--mni",      required=True, type=click.Path(exists=True, path_type=Path),
              help="MNI152 1mm brain template (.nii.gz)")
def _preprocess(manifest, out, mni):
    """N4 + RAS + isotropic + skull-strip + MNI register."""
    from .preprocess import preprocess_all
    preprocess_all(manifest, out, mni)


# ------------------------------------------------------------------
@cli.command("labels")
@click.option("--manifest", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out",      required=True, type=click.Path(path_type=Path))
def _labels(manifest, out):
    """SynthSeg pseudo-label generation."""
    from .labels import generate_labels
    generate_labels(manifest, out)


# ------------------------------------------------------------------
@cli.command("build-dataset")
@click.option("--manifest",     required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--dataset-id",   type=int, default=501)
@click.option("--dataset-name", type=str, default="ADNI")
@click.option("--test-frac",    type=float, default=0.30)
def _build(manifest, dataset_id, dataset_name, test_frac):
    """Build nnU-Net Dataset<ID>_ADNI raw layout and dataset.json."""
    from .dataset import build_nnunet_dataset
    build_nnunet_dataset(manifest, dataset_id, dataset_name, test_frac)


# ------------------------------------------------------------------
@cli.command("volumes")
@click.option("--predictions",    required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--split-metadata", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out",            required=True, type=click.Path(path_type=Path))
def _volumes(predictions, split_metadata, out):
    """Compute per-ROI volumes from predicted segmentations."""
    from .volumes import extract_volumes
    extract_volumes(predictions, split_metadata, out)


# ------------------------------------------------------------------
@cli.command("stats")
@click.option("--volumes", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--out",     required=True, type=click.Path(path_type=Path))
def _stats(volumes, out):
    """AD vs MCI vs CN statistical comparison + plots."""
    from .stats import run
    run(volumes, out)


if __name__ == "__main__":
    cli()
