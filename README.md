# EcoSense AI

AI waste-classification and batch-sorting module for the EcoSense Rwanda smart bin.

---

## Overview

EcoSense AI is a **batch-level waste sorting system** that:
1. Captures an image of waste placed in a temporary sorting chamber
2. Detects multiple objects using **YOLOv8n** (pretrained on COCO, 80 classes)
3. Maps detected labels to EcoSense waste categories (plastic, metals, biodegradable)
4. Runs a **Batch Decision Engine** that produces exactly one sorting decision:
   - **`SORT plastic`** — route the entire batch to the plastic compartment
   - **`SORT metals`** — route to the metals compartment
   - **`SORT biodegradable`** — route to the biodegradable compartment
   - **`SORT mixed`** — route to the mixed-waste compartment (when configured)
   - **`HOLD`** — uncertain, conflicting, or unrecognized batch
   - **`NO_WASTE_DETECTED`** — empty chamber

The system is designed for **offline deployment on a Raspberry Pi 5** (16 GB RAM) and uses CPU inference.

---

## Quick Start

### Installation

```bash
# Clone or download the project
cd ecosense-ai

# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install core dependencies
pip install -e ".[dev]"

# Install vision dependencies (requires internet)
pip install opencv-python-headless>=4.9 ultralytics>=8.2
```

### Run Tests

```bash
pytest
```

### Demo — Single Image

```bash
python scripts/demo_batch.py --image path/to/chamber_image.jpg
```

Output:
```json
{
  "batch_id": "chamber_image",
  "status": "SORT",
  "destination": "plastic",
  "detections": [
    {
      "label": "bottle",
      "category": "plastic",
      "confidence": 0.92,
      "bbox": [120.5, 85.0, 310.2, 420.8]
    }
  ],
  "reason": "All routable detection(s) map to 'plastic'",
  "inference_ms": 342.1
}
```

### Batch Evaluation

Process a directory of test images and generate a full report:

```bash
python scripts/run_evaluation.py --images data/images --confidence 0.40 --output results/
```

The script produces:
- JSON report with all batch results
- Summary statistics (SORT/HOLD distribution, inference times, destination breakdown)

---

## Project Structure

```
ecosense-ai/
├── data/                        # Evaluation images and annotations
│   └── README.md
├── scripts/
│   ├── demo_batch.py            # Single-image demo
│   ├── run_evaluation.py        # Batch evaluation runner
│   └── validate_dataset.py      # COCO annotation checker
├── src/ecosense_ai/
│   ├── __init__.py
│   ├── schemas.py               # Pydantic data schemas (Detection, BatchResult)
│   ├── decision.py              # Batch Decision Engine
│   ├── evaluation.py            # Batch evaluation pipeline
│   ├── config/
│   │   └── taxonomy.py          # COCO label → category → destination mappings
│   ├── data/
│   │   └── coco.py              # COCO annotation loader
│   └── detection/
│       ├── detector.py          # WasteDetector (YOLOv8n inference wrapper)
│       └── preprocessor.py      # ImagePreprocessor (validation + file loading)
└── tests/                       # 66 passing tests
    ├── test_coco.py
    ├── test_decision.py
    ├── test_evaluation.py
    ├── test_integration.py
    ├── test_preprocessor.py
    ├── test_schemas.py
    └── test_taxonomy.py
```

---

## How the Decision Engine Works

The Batch Decision Engine evaluates all detections and resolves the entire batch to exactly one action. It never guesses — when evidence is insufficient or conflicting, it returns `HOLD`.

**Decision logic (in order):**

1. **No detections at all** → `NO_WASTE_DETECTED`
2. **All detections below confidence threshold** (default 0.40) → `HOLD`
3. **All accepted detections map to UNKNOWN category** → `HOLD`
4. **Accepted detections map to multiple different destinations** →
   - If `mixed_waste_destination` is configured → `SORT mixed`
   - Otherwise → `HOLD`
5. **All accepted detections map to the same destination** → `SORT <destination>`

### Configurable Parameters

- **`confidence_threshold`**: Minimum detection confidence (default 0.40)
- **`mixed_waste_destination`**: Optional fallback for conflicting batches (default `None` → HOLD instead)

---

## Waste Category Mapping

| **EcoSense Category** | **Physical Compartment** | **COCO Labels Mapped** |
|---|---|---|
| **Plastic** | `plastic` | `bottle` (provisional — may be glass) |
| **Metal** | `metals` | `fork`, `knife`, `spoon` |
| **Biodegradable** | `biodegradable` | `banana`, `apple`, `orange`, `broccoli`, `carrot`, `hot dog`, `pizza`, `donut`, `cake`, `sandwich`, `bowl` |
| **Paper / Cardboard** | `mixed` (no dedicated compartment yet) | `book`, `newspaper` |
| **Glass** | `mixed` (no dedicated compartment yet) | `wine glass` |
| **Textile** | No route — HOLD | (no COCO class) |
| **Unknown** | HOLD | Any label not in the mapping |

The mappings are defined in `src/ecosense_ai/config/taxonomy.py` and can be edited easily without touching detection or decision logic.

---

## Known Limitations

### 1. Bottle material ambiguity

**Problem:** YOLOv8n's pretrained `bottle` class cannot distinguish plastic from glass bottles at the label level.

**Current approach:** `bottle` is provisionally mapped to `plastic` because plastic bottles are far more common than glass in Rwandan public-space waste.

**Risk:** Glass bottles will be incorrectly routed to the plastic compartment.

**Next step:** Evaluate with ground-truth images. If glass bottle mis-routing is frequent, options include:
- Fine-tuning YOLOv8n on a material-labelled dataset
- Routing `bottle` → `mixed` instead of `plastic`
- Adding a heuristic (color-based, transparency detection) as a secondary check

### 2. Metal cans not detected

**Problem:** COCO does not include an aluminium/tin `can` class. Only cutlery (`fork`, `knife`, `spoon`) maps to `metals`.

**Impact:** Aluminium cans and tin food containers will not be detected reliably.

**Next step:** Fine-tune on a custom waste dataset that includes labelled cans, or accept that cans fall through to `HOLD` / `mixed`.

### 3. No textile detection

**Problem:** COCO has no clothing or textile class suitable for waste sorting.

**Impact:** Textile waste is not recognized and will fall to `HOLD`.

---

## Deployment on Raspberry Pi 5

### 📘 Complete Deployment Guides

We've created comprehensive step-by-step guides for deploying to Raspberry Pi:

- **[RASPBERRY_PI_DEPLOYMENT.md](RASPBERRY_PI_DEPLOYMENT.md)** — Full deployment guide with detailed instructions
- **[QUICK_START_RASPBERRY_PI.md](QUICK_START_RASPBERRY_PI.md)** — One-page quick reference card

### Quick Overview

**Hardware:**
- Raspberry Pi 5 (8 GB or 16 GB RAM)
- Camera module (Pi Camera Module 3 or USB webcam, 640×480+)
- microSD card (32 GB+)

**Expected Performance:**
- Inference time: 300–600 ms per 640×640 image
- Memory usage: <2 GB
- Model size: ~6 MB (YOLOv8n)

**5-Minute Setup:**
```bash
# 1. Transfer project to Pi (via SCP, USB, or Git)
scp -r . pi@ecosense-pi.local:~/ecosense-ai

# 2. SSH into Pi and install
ssh pi@ecosense-pi.local
cd ~/ecosense-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install opencv-python-headless ultralytics

# 3. Test
pytest  # Should show 68 passed
python3 scripts/demo_batch.py --image test.jpg
```

**See [RASPBERRY_PI_DEPLOYMENT.md](RASPBERRY_PI_DEPLOYMENT.md) for:**
- Detailed OS setup instructions
- Camera configuration (Pi Camera Module + USB webcam)
- Model download and verification
- Performance benchmarking
- Troubleshooting common issues
- Auto-start on boot configuration

---

## Configuration Files

### Taxonomy (`src/ecosense_ai/config/taxonomy.py`)

Edit label-to-category and category-to-destination mappings here.

**Example:** Route paper to a dedicated compartment instead of `mixed`:

```python
CATEGORY_TO_DESTINATION: dict[WasteCategory, SortingDestination] = {
    WasteCategory.PLASTIC: SortingDestination.PLASTIC,
    WasteCategory.METAL: SortingDestination.METALS,
    WasteCategory.BIODEGRADABLE: SortingDestination.BIODEGRADABLE,
    WasteCategory.PAPER: SortingDestination.PAPER,  # New compartment
    # ...
}
```

### Decision Engine (`ecosense_ai.decision.DecisionConfig`)

Adjust confidence threshold or enable mixed-waste routing:

```python
from ecosense_ai.decision import DecisionConfig, BatchDecisionEngine
from ecosense_ai.schemas import SortingDestination

config = DecisionConfig(
    confidence_threshold=0.35,  # Lower = more permissive
    mixed_waste_destination=SortingDestination.MIXED  # Enable mixed routing
)
engine = BatchDecisionEngine(config)
```

---

## Testing Strategy

**66 tests** cover:
- **Unit tests:** Schemas, taxonomy mappings, decision logic, COCO loader
- **Integration tests:** Full detection → decision pipeline (mocked YOLO results)
- **Evaluation tests:** Batch processing, JSON report generation, summary statistics

**Test coverage:**
- ✅ All decision paths (SORT, HOLD, NO_WASTE_DETECTED)
- ✅ Confidence thresholding
- ✅ Single-category vs conflicting batches
- ✅ Mixed-waste destination routing
- ✅ Unknown category handling
- ✅ Batch ID uniqueness and inference time forwarding

**Run tests:**
```bash
pytest                     # Run all tests
pytest -v                  # Verbose output
pytest --cov=ecosense_ai   # With coverage report
```

---

## Next Steps

### Phase 6 — Raspberry Pi Hardware Testing

1. Deploy the full system on the actual Raspberry Pi 5
2. Measure real inference latency and memory usage
3. Test camera integration (640×480 frame acquisition)
4. Benchmark ONNX vs PyTorch models if optimization is needed
5. Validate the system under varied lighting conditions

### Phase 7 — Controller Integration

1. Confirm the sorting controller hardware and communication protocol (UART, USB, serial, I2C, etc.)
2. Define the command schema for sending sorting decisions to the controller
3. Implement a clean interface (`src/ecosense_ai/controller.py`) that:
   - Sends `BatchResult` decisions to the controller
   - Includes batch ID to prevent duplicate actuation
   - Validates responses from the controller
   - Handles communication errors gracefully

**Example controller interface (placeholder):**

```python
from ecosense_ai.schemas import BatchResult, SortingDestination

class SortingController:
    def send_decision(self, result: BatchResult) -> bool:
        """Send sorting decision to the controller hardware.
        
        Returns True if the controller acknowledged the command successfully.
        """
        if result.status != BatchStatus.SORT:
            # Do not actuate for HOLD or NO_WASTE_DETECTED
            return False
        
        command = {
            "batch_id": result.batch_id,
            "destination": result.destination.value,
        }
        # Send command via serial/UART/USB
        # ...
        return True
```

### Phase 8 — Fine-Tuning (Optional)

If ground-truth evaluation reveals unacceptable material mis-classification:

1. Collect a labelled dataset of waste items specific to EcoSense (plastic bottles, glass bottles, aluminium cans, food waste, etc.)
2. Annotate images in COCO format or use a tool like Label Studio / CVAT
3. Fine-tune YOLOv8n on this custom dataset:
   ```python
   from ultralytics import YOLO
   model = YOLO("yolov8n.pt")
   model.train(data="ecosense_waste.yaml", epochs=50, imgsz=640)
   ```
4. Re-evaluate and compare mAP, precision, recall across waste categories
5. Update taxonomy.py with any new label-to-category mappings

---

## License

This project is developed for the EcoSense Rwanda initiative. See LICENSE for details.

---

## Support

For questions, issues, or hardware integration support, contact the EcoSense development team.

