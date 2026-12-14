"""
demo_batch.py — Run a single batch detection from a file or camera frame.

Usage
-----
    python scripts/demo_batch.py --image path/to/image.jpg
    python scripts/demo_batch.py --image path/to/image.jpg --confidence 0.35

The script loads YOLOv8n, runs detection on the supplied image, feeds the
results through the batch decision engine, and prints the BatchResult as JSON.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

# Allow running from the project root without installing the package
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecosense_ai.decision import BatchDecisionEngine, DecisionConfig
from ecosense_ai.detection.detector import DetectorConfig, WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="EcoSense demo: single-batch detection")
    parser.add_argument("--image", required=True, help="Path to chamber image file")
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.40,
        help="Confidence threshold for the decision engine (default: 0.40)",
    )
    parser.add_argument(
        "--model",
        default="yolov8n.pt",
        help="Ultralytics model name or path (default: yolov8n.pt)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Load and validate image
    preprocessor = ImagePreprocessor()
    image = preprocessor.load_from_file(args.image)

    # Run detection
    detector = WasteDetector(DetectorConfig(model_path=args.model))
    detections, inference_ms = detector.detect(image)

    # Batch decision
    engine = BatchDecisionEngine(
        DecisionConfig(confidence_threshold=args.confidence)
    )
    result = engine.decide(detections, inference_ms=inference_ms)

    # Print result
    print(json.dumps(result.model_dump(), indent=2))


if __name__ == "__main__":
    main()
