# Convenience targets. Override the variables on the command line:
#   make preprocess ADNI_ROOT=/data/ADNI METADATA=/data/ADNIMERGE.csv

ADNI_ROOT  ?= ./data/ADNI
METADATA   ?= ./data/ADNIMERGE.csv
NIFTI_DIR  ?= ./data/nifti
PRE_DIR    ?= ./data/preprocessed
LABEL_DIR  ?= ./data/labels
PRED_DIR   ?= ./predictions
MNI        ?= ./MNI152_T1_1mm_brain.nii.gz
DATASET_ID ?= 501

.PHONY: install convert preprocess labels nnunet-format \
        volumes stats clean help

help:
	@echo "Available targets:"
	@echo "  install         Install the package (editable)"
	@echo "  convert         DICOM -> NIfTI"
	@echo "  preprocess      N4 + reorient + iso + skull-strip + MNI register"
	@echo "  labels          Generate SynthSeg pseudo-labels"
	@echo "  nnunet-format   Build Dataset501_ADNI for nnU-Net"
	@echo "  volumes         Compute per-ROI volumes from predictions"
	@echo "  stats           Run AD/MCI/CN statistical comparison"
	@echo "  clean           Remove caches (does NOT touch data)"

install:
	pip install -e .

convert:
	adni-nnunet convert --adni-root $(ADNI_ROOT) --out $(NIFTI_DIR) --metadata $(METADATA)

preprocess:
	adni-nnunet preprocess --manifest $(NIFTI_DIR)/manifest.csv --out $(PRE_DIR) --mni $(MNI)

labels:
	adni-nnunet labels --manifest $(PRE_DIR)/manifest_preprocessed.csv --out $(LABEL_DIR)

nnunet-format:
	adni-nnunet build-dataset --manifest $(LABEL_DIR)/manifest_with_labels.csv --dataset-id $(DATASET_ID)

volumes:
	adni-nnunet volumes --predictions $(PRED_DIR) \
	    --split-metadata $$nnUNet_raw/Dataset$(DATASET_ID)_ADNI/split_metadata.csv \
	    --out volumes.csv

stats:
	adni-nnunet stats --volumes volumes.csv --out analysis/figures

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .ipynb_checkpoints -exec rm -rf {} +
	rm -rf build dist *.egg-info
