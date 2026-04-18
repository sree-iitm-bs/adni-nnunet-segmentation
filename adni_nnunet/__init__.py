"""adni_nnunet: 3D segmentation of ADNI MRI using nnU-Net v2."""
__version__ = "0.1.0"

from pathlib import Path

import yaml

_CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"


def load_label_map(path: Path | None = None) -> dict:
    """Load the ROI / label definitions from configs/label_map.yaml."""
    path = path or (_CONFIG_DIR / "label_map.yaml")
    with open(path) as f:
        return yaml.safe_load(f)
