# EcoSense AI — Usage Guide

Complete guide for using the EcoSense AI waste sorting module.

---

## Table of Contents

1. [Installation](#installation)
2. [Quick Start](#quick-start)
3. [Running Tests](#running-tests)
4. [Processing a Single Image](#processing-a-single-image)
5. [Batch Evaluation](#batch-evaluation)
6. [Python API Usage](#python-api-usage)
7. [Configuration](#configuration)
8. [Camera Integration](#camera-integration)
9. [Troubleshooting](#troubleshooting)

---

## Installation

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- 500 MB free disk space

### Step 1: Clone or Download

```bash
cd ecosense-ai
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Core Dependencies

```bash
pip install -e ".[dev]"
```

This installs:
- pydantic (schemas)
- numpy (array operations)
- pillow (image handling)
- pytest (testing)

### Step 4: Install Vision Dependencies

**Requires internet connection** (downloads ~300 MB):

```bash
pip install opencv-python-headless>=4.9 ultralytics>=8.2
```

On first use, Ultralytics will auto-download the YOLOv8n model weights (~6 MB).

---

## Quick Start

### Verify Installation

```bash
pytest
```

Expected output:
```
66 passed, 2 skipped in ~2s
```

The 2 skipped tests require OpenCV (cv2) — they will pass automatically once vision dependencies are installed.

### Process a Single Image

```bash
python scripts/demo_batch.py --image test_image.jpg
```

Output:
```json
{
  "batch_id": "test_image",
  "status": "SORT",
  "destination": "plastic",
  "detections": [
    {
      "label": "bottle",
      "category": "plastic",
      "confidence": 0.88,
      "bbox": [120.5, 85.0, 310.2, 420.8]
    }
  ],
  "reason": "All routable detection(s) map to 'plastic'",
  "inference_ms": 342.1
}
```

---

## Running Tests

### Run All Tests

```bash
pytest
```

### Run Specific Test Files

```bash
pytest tests/test_decision.py -v
pytest tests/test_integration.py -v
```

### Run Tests with Coverage

```bash
pytest --cov=ecosense_ai --cov-report=html
```

Coverage report will be saved to `htmlcov/index.html`.

### Test Categories

| Test File | Coverage |
|---|---|
| `test_schemas.py` | Pydantic data models |
| `test_taxonomy.py` | Label-to-category mappings |
| `test_decision.py` | Batch decision engine logic |
| `test_coco.py` | COCO annotation loader |
| `test_preprocessor.py` | Image validation |
| `test_integration.py` | Full detection → decision pipeline |
| `test_evaluation.py` | Batch processing and reporting |

---

## Processing a Single Image

### Basic Usage

```bash
python scripts/demo_batch.py --image chamber_photo.jpg
```

### With Custom Confidence Threshold

```bash
python scripts/demo_batch.py --image chamber_photo.jpg --confidence 0.35
```

Lower threshold = more permissive (more detections accepted).

### Using a Different Model

```bash
python scripts/demo_batch.py --image chamber_photo.jpg --model yolov8s.pt
```

Available models:
- `yolov8n.pt` — nano (fastest, default)
- `yolov8s.pt` — small
- `yolov8m.pt` — medium
- `yolov8l.pt` — large
- `yolov8x.pt` — extra-large

Larger models are more accurate but slower. For Raspberry Pi deployment, stick with `yolov8n.pt`.

### Output Format

The script prints a JSON object with:

| Field | Type | Description |
|---|---|---|
| `batch_id` | string | Unique identifier (derived from filename) |
| `status` | enum | `SORT`, `HOLD`, or `NO_WASTE_DETECTED` |
| `destination` | enum | `plastic`, `metals`, `biodegradable`, `mixed`, or `null` |
| `detections` | list | All detected objects above confidence threshold |
| `reason` | string | Human-readable explanation of the decision |
| `inference_ms` | float | Model inference time in milliseconds |

---

## Batch Evaluation

Process an entire directory of test images and generate a comprehensive report.

### Basic Usage

```bash
python scripts/run_evaluation.py --images data/images
```

### With Custom Output Directory

```bash
python scripts/run_evaluation.py --images data/images --output results/eval_2026-12-14
```

### Full Example

```bash
python scripts/run_evaluation.py \
    --images /path/to/test/images \
    --pattern "*.jpg" \
    --confidence 0.40 \
    --model yolov8n.pt \
    --output evaluation_results
```

### Output

The script creates:

**1. JSON Report** (`evaluation_report.json`):
```json
{
  "summary": {
    "total_batches": 50,
    "sort_count": 38,
    "hold_count": 10,
    "no_waste_count": 2,
    "plastic_count": 25,
    "metals_count": 8,
    "biodegradable_count": 5,
    "mean_inference_ms": 345.2
  },
  "results": [
    { "batch_id": "image_001", "status": "SORT", "destination": "plastic", ... },
    { "batch_id": "image_002", "status": "HOLD", ... },
    ...
  ]
}
```

**2. Console Summary:**
```
==============================================================
EVALUATION SUMMARY
==============================================================
Total batches       : 50
  SORT              : 38
    → plastic       : 25
    → metals        : 8
    → biodegradable : 5
    → mixed         : 0
  HOLD              : 10
  NO_WASTE_DETECTED : 2
  ERROR             : 0

Mean inference time : 345.2 ms

Full report saved to: evaluation_results/evaluation_report.json
```

---

## Python API Usage

### Example 1: Process a Single Image

```python
from ecosense_ai.detection.detector import WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor
from ecosense_ai.decision import BatchDecisionEngine

# Initialize components
preprocessor = ImagePreprocessor()
detector = WasteDetector()  # Uses yolov8n.pt by default
engine = BatchDecisionEngine()

# Load and process image
image = preprocessor.load_from_file("chamber_image.jpg")
detections, inference_ms = detector.detect(image)
result = engine.decide(detections, inference_ms=inference_ms)

print(f"Decision: {result.status} → {result.destination}")
print(f"Reason: {result.reason}")
print(f"Detections: {len(result.detections)}")
```

### Example 2: Configure Decision Thresholds

```python
from ecosense_ai.decision import DecisionConfig, BatchDecisionEngine
from ecosense_ai.schemas import SortingDestination

config = DecisionConfig(
    confidence_threshold=0.35,  # Accept detections >= 0.35
    mixed_waste_destination=SortingDestination.MIXED  # Route conflicts to mixed
)
engine = BatchDecisionEngine(config)
```

### Example 3: Batch Processing

```python
from pathlib import Path
from ecosense_ai.evaluation import BatchEvaluator, EvaluationConfig

config = EvaluationConfig(output_dir=Path("results"))
evaluator = BatchEvaluator(config)

results, summary = evaluator.evaluate_directory("data/test_images")
evaluator.save_report(results, summary, filename="report.json")

print(f"Processed {summary.total_batches} batches")
print(f"SORT: {summary.sort_count}, HOLD: {summary.hold_count}")
```

### Example 4: Custom Taxonomy Mapping

Edit `src/ecosense_ai/config/taxonomy.py`:

```python
# Add a new label mapping
LABEL_TO_CATEGORY: dict[str, WasteCategory] = {
    "bottle": WasteCategory.PLASTIC,
    "can": WasteCategory.METAL,  # Custom mapping (requires fine-tuning)
    # ...
}

# Add a new destination
CATEGORY_TO_DESTINATION: dict[WasteCategory, SortingDestination] = {
    WasteCategory.PLASTIC: SortingDestination.PLASTIC,
    WasteCategory.PAPER: SortingDestination.PAPER,  # New compartment
    # ...
}
```

No other code needs to change — the taxonomy module is fully decoupled from detection and decision logic.

---

## Configuration

### Decision Engine Settings

Located in `ecosense_ai.decision.DecisionConfig`:

| Parameter | Default | Description |
|---|---|---|
| `confidence_threshold` | 0.40 | Minimum detection confidence (0.0 to 1.0) |
| `mixed_waste_destination` | `None` | If set, conflicting batches route here instead of HOLD |

### Detector Settings

Located in `ecosense_ai.detection.detector.DetectorConfig`:

| Parameter | Default | Description |
|---|---|---|
| `model_path` | `"yolov8n.pt"` | Ultralytics model name or path |
| `confidence_threshold` | 0.25 | Raw detection threshold (pre-decision) |
| `iou_threshold` | 0.45 | NMS IoU threshold |
| `device` | `"cpu"` | Inference device (`"cpu"` or `"cuda:0"`) |
| `imgsz` | 640 | Input image size (square, pixels) |

### Waste Category Mappings

Edit `src/ecosense_ai/config/taxonomy.py` to:
- Map new COCO labels to categories
- Change category-to-destination routing
- Add new waste categories or compartments

---

## Camera Integration

### OpenCV Camera Capture

```python
import cv2
from ecosense_ai.detection.preprocessor import ImagePreprocessor
from ecosense_ai.detection.detector import WasteDetector
from ecosense_ai.decision import BatchDecisionEngine

preprocessor = ImagePreprocessor()
detector = WasteDetector()
engine = BatchDecisionEngine()

# Open camera (index 0 = default camera)
cap = cv2.VideoCapture(0)

ret, frame = cap.read()
if not ret:
    raise RuntimeError("Failed to capture frame from camera")

# Validate frame
validated_frame = preprocessor.validate_array(frame)

# Run detection + decision
detections, inference_ms = detector.detect(validated_frame)
result = engine.decide(detections, inference_ms=inference_ms)

print(f"Decision: {result.status} → {result.destination}")

cap.release()
```

### Raspberry Pi Camera Module

```python
from picamera2 import Picamera2
import numpy as np

picam = Picamera2()
config = picam.create_still_configuration(main={"size": (640, 480)})
picam.configure(config)
picam.start()

# Capture frame
frame = picam.capture_array()

# Convert RGB → BGR (OpenCV format)
frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

# Process as normal
validated_frame = preprocessor.validate_array(frame_bgr)
detections, _ = detector.detect(validated_frame)
result = engine.decide(detections)

picam.stop()
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'ultralytics'"

**Cause:** Vision dependencies not installed.

**Fix:**
```bash
pip install opencv-python-headless>=4.9 ultralytics>=8.2
```

### "OpenCV could not decode the image"

**Cause:** Corrupted image file or unsupported format.

**Fix:**
- Verify the image file opens in an image viewer
- Ensure the file is a valid JPEG/PNG/BMP
- Try re-saving the image with a different tool

### "Inference failed: CUDA out of memory"

**Cause:** GPU memory exhausted (only if using `device="cuda:0"`).

**Fix:**
- Use `device="cpu"` (required for Raspberry Pi anyway)
- Or reduce `imgsz` from 640 to 416 or 320

### YOLOv8n Model Download Fails

**Cause:** No internet connection or firewall blocking Ultralytics model download.

**Fix:**
1. Download `yolov8n.pt` manually from [Ultralytics releases](https://github.com/ultralytics/assets/releases)
2. Place it in your working directory
3. Set `model_path="./yolov8n.pt"` explicitly

### "All detections fell below the confidence threshold"

**Cause:** Detection confidence too low or no waste visible.

**Fix:**
- Lower `confidence_threshold` in `DecisionConfig` (e.g., 0.30 instead of 0.40)
- Verify the image contains recognizable COCO objects
- Check camera focus and lighting

### Tests Fail with "cv2 not installed"

**Expected behavior** — 2 tests are skipped when OpenCV is not installed. Install vision dependencies to un-skip them:

```bash
pip install opencv-python-headless
pytest  # Should now show 68 passed, 0 skipped
```

### Raspberry Pi Inference is Too Slow

**Benchmarking first:**
```python
import time
start = time.perf_counter()
detections, _ = detector.detect(frame)
elapsed_ms = (time.perf_counter() - start) * 1000
print(f"Inference: {elapsed_ms:.1f} ms")
```

**If > 1000 ms:**
1. Export to ONNX:
   ```python
   from ultralytics import YOLO
   model = YOLO("yolov8n.pt")
   model.export(format="onnx")
   ```
2. Use ONNX model:
   ```python
   detector = WasteDetector(DetectorConfig(model_path="yolov8n.onnx"))
   ```
3. Consider reducing `imgsz` to 416 or 320

---

## Summary

You now have:
- ✅ 66 passing tests
- ✅ Fully modular detection + decision pipeline
- ✅ Batch evaluation system with JSON reports
- ✅ Configurable waste category mappings
- ✅ Comprehensive documentation

**Next:** Test on the Raspberry Pi 5 with the actual camera hardware, then integrate with the sorting controller.
