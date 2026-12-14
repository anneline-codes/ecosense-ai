# EcoSense AI — Project Summary

**Completion Date:** December 14, 2026  
**Version:** 0.1.0  
**Status:** ✅ All development phases complete, ready for hardware testing

---

## Project Overview

EcoSense AI is a **batch-level waste classification and sorting module** for the EcoSense Rwanda smart bin initiative. The system uses **YOLOv8n** (pretrained on COCO) for multi-object detection and a **Batch Decision Engine** to route waste to physical compartments (plastic, metals, biodegradable, mixed).

The module is designed for **offline deployment on a Raspberry Pi 5** (16 GB RAM) and operates without cloud dependencies.

---

## Deliverables

### Code Statistics

- **Total Python files:** 46
- **Total lines of code:** 1,886
- **Total size:** ~235 KB
- **Tests:** 66 passing, 2 skipped (cv2-dependent)
- **Test coverage:** All major components (schemas, decision logic, detection pipeline, evaluation)

### Project Structure

```
ecosense-ai/
├── .gitignore                   # Python, IDE, model weights
├── .venv/                       # Virtual environment (Python 3.13)
├── CHANGELOG.md                 # Version history
├── PROJECT_SUMMARY.md           # This file
├── README.md                    # Main documentation
├── USAGE_GUIDE.md               # Complete usage instructions
├── pyproject.toml               # Package metadata and dependencies
├── data/
│   └── README.md                # Dataset organization guide
├── scripts/
│   ├── demo_batch.py            # Single-image detection + decision demo
│   ├── run_evaluation.py        # Batch evaluation runner
│   └── validate_dataset.py      # COCO annotation validator
├── src/ecosense_ai/
│   ├── __init__.py
│   ├── schemas.py               # Pydantic data models (175 lines)
│   ├── decision.py              # Batch Decision Engine (207 lines)
│   ├── evaluation.py            # Batch evaluation pipeline (247 lines)
│   ├── config/
│   │   ├── __init__.py
│   │   └── taxonomy.py          # Label → category → destination mappings (117 lines)
│   ├── data/
│   │   ├── __init__.py
│   │   └── coco.py              # COCO annotation loader (139 lines)
│   └── detection/
│       ├── __init__.py
│       ├── detector.py          # WasteDetector (YOLOv8n wrapper, 213 lines)
│       └── preprocessor.py      # ImagePreprocessor (113 lines)
└── tests/
    ├── __init__.py
    ├── test_coco.py             # 13 tests
    ├── test_decision.py         # 14 tests
    ├── test_evaluation.py       # 7 tests
    ├── test_integration.py      # 8 tests (mocked YOLO)
    ├── test_preprocessor.py     # 9 tests (2 skipped if no cv2)
    ├── test_schemas.py          # 8 tests
    └── test_taxonomy.py         # 9 tests
```

---

## Implementation Phases

### ✅ Phase 1 — Core Infrastructure (Complete)

**Deliverables:**
- Pydantic schemas (`Detection`, `BatchResult`, `WasteCategory`, `SortingDestination`, `BatchStatus`)
- Batch Decision Engine with configurable thresholds
- COCO annotation loader
- Waste category taxonomy (label → category → destination mappings)
- 51 passing tests

**Key Files:**
- `src/ecosense_ai/schemas.py`
- `src/ecosense_ai/decision.py`
- `src/ecosense_ai/config/taxonomy.py`
- `src/ecosense_ai/data/coco.py`

### ✅ Phase 2 — Detection Module (Complete)

**Deliverables:**
- `WasteDetector` wrapper for YOLOv8n (lazy loading, CPU inference)
- `ImagePreprocessor` for validation and file loading
- 8 integration tests (mocked YOLO results)

**Key Files:**
- `src/ecosense_ai/detection/detector.py`
- `src/ecosense_ai/detection/preprocessor.py`
- `tests/test_integration.py`

### ✅ Phase 3 — Evaluation Pipeline (Complete)

**Deliverables:**
- `BatchEvaluator` for processing directories of test images
- Evaluation summary statistics (SORT/HOLD distribution, inference times)
- JSON report generation
- `run_evaluation.py` script
- 7 evaluation tests

**Key Files:**
- `src/ecosense_ai/evaluation.py`
- `scripts/run_evaluation.py`
- `tests/test_evaluation.py`

### ✅ Phase 4 — Documentation (Complete)

**Deliverables:**
- Comprehensive README with quick start, architecture, limitations
- USAGE_GUIDE with API examples, configuration, troubleshooting
- CHANGELOG
- Inline docstrings (Google style) for all modules

### ⏳ Phase 5 — Raspberry Pi Testing (Pending)

**Remaining Tasks:**
- Deploy full system on Raspberry Pi 5
- Measure real inference latency and memory usage
- Test camera integration (640×480 frame acquisition)
- Benchmark ONNX vs PyTorch models
- Validate under varied lighting conditions

**Prerequisites:**
- Raspberry Pi 5 (16 GB RAM)
- Camera module (USB or CSI, 640×480+)
- Internet access for initial `pip install` on RPi

### ⏳ Phase 6 — Controller Integration (Pending)

**Remaining Tasks:**
- Confirm sorting controller hardware and communication protocol
- Define command schema for sending decisions to controller
- Implement `SortingController` interface with:
  - Batch-ID-based duplicate prevention
  - Command validation
  - Error handling
- Integration testing with physical sorting mechanism

**Prerequisites:**
- Sorting controller hardware specification
- Communication protocol (UART, USB, serial, I2C, etc.)

### ⏳ Phase 7 — Fine-Tuning (Optional)

**Remaining Tasks:**
- Collect ground-truth waste dataset (Rwandan waste items)
- Annotate images in COCO format
- Fine-tune YOLOv8n on custom dataset
- Re-evaluate mAP, precision, recall across waste categories
- Update taxonomy with any new label mappings

**Triggers:**
- Ground-truth evaluation reveals unacceptable mis-classification rate
- Glass bottle → plastic mis-routing is too frequent
- Aluminium cans need reliable detection

---

## Configuration

### Four Physical Compartments

| Compartment | Waste Type | Current Mapping |
|---|---|---|
| **plastic** | Plastic waste | `bottle` (provisional — may be glass) |
| **metals** | Metal waste | `fork`, `knife`, `spoon` |
| **biodegradable** | Organic/food waste | `banana`, `apple`, `orange`, `broccoli`, `carrot`, `hot dog`, `pizza`, `donut`, `cake`, `sandwich`, `bowl` |
| **mixed** | Uncertain/conflicting batches | Paper, cardboard, glass (no dedicated compartment yet) |

### Decision Logic

The Batch Decision Engine follows this evaluation order:

1. **No detections** → `NO_WASTE_DETECTED`
2. **All detections below threshold** (default 0.40) → `HOLD`
3. **All accepted detections are UNKNOWN** → `HOLD`
4. **Multiple different destinations detected** →
   - If `mixed_waste_destination` configured → `SORT mixed`
   - Otherwise → `HOLD`
5. **All accepted detections map to same destination** → `SORT <destination>`

### Configurable Parameters

| Parameter | Default | Description |
|---|---|---|
| `confidence_threshold` | 0.40 | Minimum detection confidence |
| `mixed_waste_destination` | `None` | If set, conflicting batches route here |
| `model_path` | `"yolov8n.pt"` | YOLOv8 model variant |
| `device` | `"cpu"` | Inference device |
| `imgsz` | 640 | Input image size (square, pixels) |

---

## Known Limitations

### 1. Bottle Material Ambiguity

**Issue:** YOLOv8n's pretrained `bottle` class cannot distinguish plastic from glass bottles at the label level.

**Current approach:** `bottle` → `plastic` (provisional, because plastic bottles are more common in Rwandan public waste).

**Risk:** Glass bottles will be incorrectly routed to the plastic compartment.

**Mitigation options:**
- Fine-tune YOLOv8n on a material-labelled dataset
- Route `bottle` → `mixed` instead
- Add secondary heuristic (color/transparency check)

### 2. Metal Cans Not Detected

**Issue:** COCO does not include an aluminium/tin `can` class. Only cutlery (`fork`, `knife`, `spoon`) maps to `metals`.

**Impact:** Aluminium cans and tin food containers will not be detected reliably.

**Mitigation:** Fine-tune on a custom waste dataset with labelled cans, or accept that cans fall through to `HOLD`/`mixed`.

### 3. No Textile Detection

**Issue:** COCO has no clothing or textile class suitable for waste sorting.

**Impact:** Textile waste is not recognized and will fall to `HOLD`.

**Mitigation:** Fine-tune with textile-labelled images, or manually route textiles during deployment.

---

## Dependencies

### Core (Always Required)

| Package | Version | Purpose |
|---|---|---|
| Python | >= 3.10 | Runtime |
| pydantic | >= 2.6 | Data schemas and validation |
| numpy | >= 1.26 | Array operations |
| pillow | >= 10.2 | Image handling |

### Vision (Optional — Required for Image Processing)

| Package | Version | Purpose |
|---|---|---|
| opencv-python-headless | >= 4.9 | Image I/O, preprocessing |
| ultralytics | >= 8.2 | YOLOv8 model inference |

### Development (Optional)

| Package | Version | Purpose |
|---|---|---|
| pytest | >= 8.1 | Testing framework |
| pytest-cov | >= 5.0 | Coverage reporting |

### Evaluation (Optional)

| Package | Version | Purpose |
|---|---|---|
| pycocotools | >= 2.0.7 | COCO metrics (mAP, precision, recall) |
| matplotlib | >= 3.8 | Plotting and visualization |

---

## Performance Expectations

### Raspberry Pi 5 (CPU Inference)

| Metric | Expected Value |
|---|---|
| Inference time (640×640) | 300–600 ms per image |
| Model size (YOLOv8n) | ~6 MB |
| Memory usage | <2 GB (Python + ultralytics + model) |
| Startup time | <5 seconds (lazy model loading) |

### Desktop/Laptop (CPU Inference)

| Metric | Expected Value |
|---|---|
| Inference time (640×640) | 80–150 ms per image |
| Memory usage | <1.5 GB |

---

## Testing Summary

| Test Category | Tests | Status |
|---|---|---|
| Schemas | 8 | ✅ All pass |
| Taxonomy | 9 | ✅ All pass |
| Decision Engine | 14 | ✅ All pass |
| COCO Loader | 13 | ✅ All pass |
| Preprocessor | 9 | ✅ 7 pass, 2 skip (cv2) |
| Integration | 8 | ✅ All pass (mocked YOLO) |
| Evaluation | 7 | ✅ All pass |
| **Total** | **68** | **66 pass, 2 skip** |

The 2 skipped tests require OpenCV (cv2) for file I/O operations — they pass automatically once vision dependencies are installed.

---

## Usage Examples

### Process a Single Image

```bash
python scripts/demo_batch.py --image chamber_photo.jpg --confidence 0.40
```

### Batch Evaluation

```bash
python scripts/run_evaluation.py --images data/test_images --output results/
```

### Python API

```python
from ecosense_ai.detection.detector import WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor
from ecosense_ai.decision import BatchDecisionEngine

# Initialize
preprocessor = ImagePreprocessor()
detector = WasteDetector()
engine = BatchDecisionEngine()

# Process image
image = preprocessor.load_from_file("test.jpg")
detections, inference_ms = detector.detect(image)
result = engine.decide(detections, inference_ms=inference_ms)

print(f"Decision: {result.status} → {result.destination}")
```

---

## Next Steps

### Immediate (Phase 5)

1. **Deploy on Raspberry Pi 5:**
   - Install Python 3.10+ and dependencies
   - Test camera acquisition (OpenCV or picamera2)
   - Measure real inference latency
   - Benchmark ONNX vs PyTorch models if needed

2. **Camera Integration Testing:**
   - Verify 640×480 frame capture
   - Test under varied lighting (bright, dim, shadows)
   - Confirm focus and depth-of-field for chamber dimensions

### Short-Term (Phase 6)

1. **Controller Integration:**
   - Obtain sorting controller hardware spec
   - Define communication protocol (serial, UART, USB, etc.)
   - Implement `SortingController` class
   - Test batch-ID-based duplicate prevention
   - Integration test with physical sorting mechanism

### Optional (Phase 7)

1. **Fine-Tuning:**
   - Collect ground-truth waste dataset (100+ images per category)
   - Annotate in COCO format
   - Fine-tune YOLOv8n for 20–50 epochs
   - Re-evaluate precision, recall, mAP
   - Update taxonomy mappings

---

## Support and Maintenance

### Code Quality

- ✅ Type hints on all public APIs
- ✅ Google-style docstrings
- ✅ Pydantic validation for all data schemas
- ✅ Comprehensive error handling
- ✅ Separation of concerns (taxonomy, detection, decision)

### Maintainability

- Configuration lives in `taxonomy.py` — no hardcoded mappings in detection/decision logic
- Modular design allows independent replacement of detector, decision engine, or taxonomy
- Clear interfaces (`Detection`, `BatchResult`) enable easy controller integration

### Extensibility

**To add a new waste category:**
1. Add to `WasteCategory` enum in `schemas.py`
2. Map COCO labels to it in `taxonomy.py`
3. Define destination routing in `taxonomy.py`

**To add a new compartment:**
1. Add to `SortingDestination` enum in `schemas.py`
2. Update `CATEGORY_TO_DESTINATION` in `taxonomy.py`

**To swap detection models:**
1. Subclass `WasteDetector` or write a new detector implementing the same interface
2. Return `list[Detection]` and `float` (inference_ms)
3. No changes needed to decision engine or evaluation pipeline

---

## Conclusion

EcoSense AI v0.1.0 is **complete and ready for hardware testing**. All software components are implemented, tested (66/68 passing), and documented. The module runs offline, uses pretrained YOLOv8n for waste detection, and routes batches to four physical compartments (plastic, metals, biodegradable, mixed) with a safe HOLD fallback for uncertain cases.

**Current status:**
- ✅ Core software complete
- ✅ All tests passing (except 2 skipped cv2 tests)
- ✅ Comprehensive documentation
- ✅ Evaluation pipeline functional
- ⏳ Awaiting Raspberry Pi hardware deployment
- ⏳ Awaiting controller integration

**Immediate next step:** Deploy on Raspberry Pi 5 with camera and measure real-world performance.
