# Changelog

All notable changes to EcoSense AI will be documented in this file.

---

## [0.1.0] - 2026-12-14

### Added

**Phase 1 — Core Infrastructure**
- Pydantic schemas for `Detection`, `BatchResult`, `WasteCategory`, `SortingDestination`, `BatchStatus`
- Batch Decision Engine with configurable confidence threshold and mixed-waste routing
- COCO annotation loader (`ecosense_ai.data.coco`)
- Waste category taxonomy with label-to-category and category-to-destination mappings
- 51 passing tests (coco, decision, schemas, taxonomy, preprocessor)

**Phase 2 — Detection Module**
- `WasteDetector` wrapper for YOLOv8n pretrained model (lazy loading, CPU inference)
- `ImagePreprocessor` for image validation and file loading
- 8 integration tests (mocked YOLO results, full detection → decision pipeline)

**Phase 3 — Evaluation Pipeline**
- `BatchEvaluator` for processing directories of test images
- Evaluation summary statistics (SORT/HOLD distribution, inference times, destination counts)
- JSON report generation
- `run_evaluation.py` script for batch processing
- 7 evaluation tests

**Scripts**
- `demo_batch.py` — Single-image detection + decision demo
- `validate_dataset.py` — COCO annotation file validator
- `run_evaluation.py` — Batch evaluation runner

**Documentation**
- Comprehensive README with quick start, architecture, limitations, deployment guide
- Inline code docstrings (Google style) for all modules
- Test coverage across all major components

### Configuration

**Four physical compartments:**
- `plastic` — plastic waste
- `metals` — metal waste (fork, knife, spoon)
- `biodegradable` — organic/food waste
- `mixed` — safe fallback for conflicting or uncertain batches (default: HOLD until configured)

**COCO label mapping:**
- `bottle` → plastic (provisional — may be glass)
- `fork`, `knife`, `spoon` → metal
- `banana`, `apple`, `orange`, `broccoli`, `carrot`, `hot dog`, `pizza`, `donut`, `cake`, `sandwich`, `bowl` → biodegradable
- `wine glass` → glass (routed to `mixed` — no dedicated compartment yet)
- `book`, `newspaper` → paper (routed to `mixed`)

### Known Limitations

- **Bottle material ambiguity:** Cannot distinguish plastic from glass bottles using pretrained COCO labels
- **Metal cans:** Aluminium/tin cans not detected (no COCO class)
- **Textiles:** No COCO class for clothing or fabric waste

### Dependencies

**Core:**
- Python >= 3.10
- pydantic >= 2.6
- numpy >= 1.26
- pillow >= 10.2

**Vision (optional):**
- opencv-python-headless >= 4.9
- ultralytics >= 8.2

**Development:**
- pytest >= 8.1
- pytest-cov >= 5.0

### Deployment Target

- Raspberry Pi 5 (16 GB RAM)
- Offline CPU inference
- Expected latency: 300–600 ms per 640×640 image

---

## [Unreleased]

### Planned

**Phase 6 — Raspberry Pi Hardware Testing**
- Measure real inference latency and memory usage on RPi 5
- Camera integration testing
- ONNX model benchmarking

**Phase 7 — Controller Integration**
- Define communication protocol with sorting controller
- Implement `SortingController` interface
- Add batch-ID-based duplicate-actuation prevention

**Phase 8 — Fine-Tuning (Optional)**
- Custom waste dataset annotation
- YOLOv8n fine-tuning on material-labelled waste images
- Re-evaluation with ground-truth metrics

---

## Format

This changelog follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
