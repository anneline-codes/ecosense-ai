"""
run_evaluation.py — Run batch evaluation on a directory of chamber images.

Usage
-----
    python scripts/run_evaluation.py --images data/images --pattern "*.jpg"
    python scripts/run_evaluation.py --images data/images --confidence 0.35 --output results/

The script processes all matching images, runs detection + decision on each,
and saves a JSON report with results and summary statistics.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecosense_ai.decision import DecisionConfig
from ecosense_ai.detection.detector import DetectorConfig
from ecosense_ai.evaluation import BatchEvaluator, EvaluationConfig

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="EcoSense batch evaluation: process chamber images and generate report"
    )
    parser.add_argument(
        "--images", required=True, help="Directory containing chamber images"
    )
    parser.add_argument(
        "--pattern",
        default="*.jpg",
        help="Glob pattern for image files (default: *.jpg)",
    )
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
    parser.add_argument(
        "--output",
        default="evaluation_output",
        help="Output directory for JSON report (default: evaluation_output)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Configure evaluation
    config = EvaluationConfig(
        detector_config=DetectorConfig(model_path=args.model),
        decision_config=DecisionConfig(confidence_threshold=args.confidence),
        output_dir=Path(args.output),
    )

    evaluator = BatchEvaluator(config)

    # Run evaluation
    print(f"Processing images in: {args.images}")
    results, summary = evaluator.evaluate_directory(args.images, pattern=args.pattern)

    # Save report
    report_path = evaluator.save_report(results, summary)

    # Print summary
    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Total batches       : {summary.total_batches}")
    print(f"  SORT              : {summary.sort_count}")
    print(f"    → plastic       : {summary.plastic_count}")
    print(f"    → metals        : {summary.metals_count}")
    print(f"    → biodegradable : {summary.biodegradable_count}")
    print(f"    → mixed         : {summary.mixed_count}")
    print(f"  HOLD              : {summary.hold_count}")
    print(f"  NO_WASTE_DETECTED : {summary.no_waste_count}")
    print(f"  ERROR             : {summary.error_count}")

    if summary.mean_inference_ms is not None:
        print(f"\nMean inference time : {summary.mean_inference_ms:.1f} ms")

    print(f"\nFull report saved to: {report_path.resolve()}")


if __name__ == "__main__":
    main()
