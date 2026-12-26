# Project Memory Graph (Safaitic OCR)

## Architecture
- **Primary OCR Algorithm**: YOLO (Object Detection approach) [Migrated from CRNN]
- **Target Classes**: 28 Safaitic characters (Unicode U+10A80-U+10A9F).
- **Core Library**: `ultralytics` (YOLOv8/11)

## Directory Structure & Roles
- `data/charset/`: Definitions for Unicode and legacy charsets mapping.
- `data/raw/`: Original OCIANA dataset and CSVs.
- `src/data/yolo_synthetic_generator.py`: Generates images and YOLO-format bounding box labels.
- `configs/safaitic_yolo.yaml`: YOLO hyperparameter and dataset configuration.
- `scratch/`: Experimental scripts and generated samples.

## Current Stage
- **Phase 6 (Pre-training)**: Preparing YOLO pipelines and dataset generation.
