# Changelog

## [Unreleased]
### Added
- `GRAPH_MEMORY.md` to track project state and architecture mentally without reloading files.
- `src/data/yolo_synthetic_generator.py` V3: Complete rewrite with all specifications:
  - Stone textures (basalt, flint, sandstone)
  - Patina effect (text color derived from background ±10-20%)
  - Multiple writing directions (horizontal RTL/LTR 50%, vertical TTB/BTT 30%, diagonal 20%)
  - Image dimensions: 1600×400 (horizontal), 400×1600 (vertical)
  - Text length: 10-60 chars from OCIANA corpus
  - Augmentations: rotation, Gaussian noise, blur weathering, brightness/contrast
  - Triple output per image: .jpg + .txt (YOLO) + _unicode.txt
- `configs/safaitic_yolo.yaml`: YOLO dataset configuration with 28+5 classes.
- `configs/safaitic_chunked.yaml`: Configuration specifically for the chunked dynamic training pipeline.
- `src/training/train_yolo.py`: YOLOv8 training script.
- `src/training/train_chunked.py`: Advanced continual learning pipeline supporting on-the-fly chunked generation, static validation set, and replay buffer (15% retention) to prevent catastrophic forgetting.
- `src/inference/predict_yolo.py`: YOLO inference script with RTL box sorting.
- Version 2 synthetic generator logic capable of generating Unicode right-to-left realistic text with stone textures.

### Changed
- **Architectural Shift**: Transitioned project planning from CRNN pipeline to YOLO object-detection pipeline based on professor's feedback.

### Fixed
- Fixed bug in legacy data generator causing it to fallback to `MONGOLIAN_LETTERS` instead of `SAFAITIC_GLYPHS`.
- Fixed console printing errors caused by Windows `cp1256` lacking Safaitic unicode support.
