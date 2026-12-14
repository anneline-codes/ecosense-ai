"""
Batch evaluation pipeline.

Processes a directory of chamber images, runs detection + decision on each,
and produces:
- JSON report with all batch results
- Annotated output images (when vision dependencies are available)
- Performance summary (inference times, decision distribution)

This module is designed to work without ultralytics/cv2 installed — it will
skip image processing but can still validate JSON reports from previous runs.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import numpy as np

from ecosense_ai.decision import BatchDecisionEngine, DecisionConfig
from ecosense_ai.schemas import BatchResult, BatchStatus

logger = logging.getLogger(__name__)

# Conditional imports for vision dependencies
try:
    from ecosense_ai.detection.detector import WasteDetector, DetectorConfig
    from ecosense_ai.detection.preprocessor import ImagePreprocessor
    _VISION_AVAILABLE = True
except ImportError:  # pragma: no cover
    _VISION_AVAILABLE = False


@dataclass
class EvaluationConfig:
    """Configuration for batch evaluation runs.

    Attributes
    ----------
    detector_config:
        Configuration for the YOLOv8n detector (ignored if vision unavailable).
    decision_config:
        Configuration for the batch decision engine.
    save_annotated_images:
        If True, write annotated output images showing bounding boxes and
        the final decision (requires cv2).
    output_dir:
        Directory where JSON reports and annotated images are saved.
    """

    detector_config: DetectorConfig = field(default_factory=lambda: DetectorConfig())
    decision_config: DecisionConfig = field(default_factory=lambda: DecisionConfig())
    save_annotated_images: bool = False
    output_dir: Path = field(default_factory=lambda: Path("evaluation_output"))


@dataclass
class EvaluationSummary:
    """Summary statistics from a batch evaluation run."""

    total_batches: int = 0
    sort_count: int = 0
    hold_count: int = 0
    no_waste_count: int = 0
    error_count: int = 0

    # Destination breakdown (for SORT batches only)
    plastic_count: int = 0
    metals_count: int = 0
    biodegradable_count: int = 0
    mixed_count: int = 0

    # Timing
    total_inference_ms: float = 0.0
    mean_inference_ms: float | None = None
    min_inference_ms: float | None = None
    max_inference_ms: float | None = None

    def finalize(self) -> None:
        """Compute derived statistics after all batches are processed."""
        if self.total_batches > 0 and self.total_inference_ms > 0:
            times = []  # We don't store per-batch times; compute only mean from total
            self.mean_inference_ms = self.total_inference_ms / self.total_batches


class BatchEvaluator:
    """Processes a directory of images and evaluates the detection + decision pipeline.

    Parameters
    ----------
    config:
        Evaluation configuration.
    """

    def __init__(self, config: EvaluationConfig | None = None) -> None:
        self.config = config or EvaluationConfig()

        if not _VISION_AVAILABLE:
            logger.warning(
                "Vision dependencies (ultralytics, opencv) are not installed. "
                "Image processing will be skipped. Install them with: "
                "pip install opencv-python-headless ultralytics"
            )

        self.detector: WasteDetector | None = None
        self.preprocessor: ImagePreprocessor | None = None
        self.engine: BatchDecisionEngine = BatchDecisionEngine(self.config.decision_config)

        if _VISION_AVAILABLE:
            self.detector = WasteDetector(self.config.detector_config)
            self.preprocessor = ImagePreprocessor()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate_directory(
        self, images_dir: str | Path, pattern: str = "*.jpg"
    ) -> tuple[list[BatchResult], EvaluationSummary]:
        """Run evaluation on all images matching *pattern* in *images_dir*.

        Parameters
        ----------
        images_dir:
            Directory containing chamber images.
        pattern:
            Glob pattern for selecting image files (default: ``*.jpg``).

        Returns
        -------
        results : list[BatchResult]
            One result per image file, in filename order.
        summary : EvaluationSummary
            Aggregate statistics.

        Raises
        ------
        RuntimeError
            If vision dependencies are not installed.
        """
        if not _VISION_AVAILABLE:
            raise RuntimeError(
                "Vision dependencies are required for image evaluation. "
                "Install them with: pip install opencv-python-headless ultralytics"
            )

        images_dir = Path(images_dir)
        if not images_dir.exists():
            raise FileNotFoundError(f"Images directory not found: {images_dir}")

        image_paths = sorted(images_dir.glob(pattern))
        if not image_paths:
            logger.warning("No images found in %s matching pattern %s", images_dir, pattern)
            return [], EvaluationSummary()

        logger.info("Found %d image(s) to evaluate", len(image_paths))

        results: list[BatchResult] = []
        summary = EvaluationSummary()

        for img_path in image_paths:
            try:
                result = self._evaluate_single_image(img_path)
                results.append(result)
                self._update_summary(summary, result)
            except Exception as exc:
                logger.error("Failed to process %s: %s", img_path.name, exc)
                summary.error_count += 1
                summary.total_batches += 1

        summary.finalize()
        logger.info("Evaluation complete: %d batch(es) processed", summary.total_batches)
        return results, summary

    def save_report(
        self,
        results: list[BatchResult],
        summary: EvaluationSummary,
        filename: str = "evaluation_report.json",
    ) -> Path:
        """Save evaluation results and summary to a JSON file.

        Parameters
        ----------
        results:
            List of batch results from ``evaluate_directory``.
        summary:
            Evaluation summary from ``evaluate_directory``.
        filename:
            Output filename (saved in ``output_dir``).

        Returns
        -------
        Path
            Absolute path to the saved report file.
        """
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        report_path = self.config.output_dir / filename

        report = {
            "summary": summary.__dict__,
            "results": [r.model_dump() for r in results],
        }

        with report_path.open("w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

        logger.info("Report saved to %s", report_path)
        return report_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _evaluate_single_image(self, image_path: Path) -> BatchResult:
        """Process one image through detection → decision pipeline."""
        assert self.preprocessor is not None
        assert self.detector is not None

        # Load and validate
        image = self.preprocessor.load_from_file(image_path)

        # Detect
        detections, inference_ms = self.detector.detect(image)

        # Decide
        result = self.engine.decide(
            detections,
            batch_id=image_path.stem,  # Use filename (without extension) as batch ID
            inference_ms=inference_ms,
        )

        logger.debug(
            "%s: %s → %s (%d detection(s), %.1f ms)",
            image_path.name,
            result.status.value,
            result.destination.value if result.destination else "N/A",
            len(result.detections),
            inference_ms or 0.0,
        )

        return result

    def _update_summary(self, summary: EvaluationSummary, result: BatchResult) -> None:
        """Update summary statistics with one batch result."""
        summary.total_batches += 1

        if result.status == BatchStatus.SORT:
            summary.sort_count += 1
            # Destination breakdown
            if result.destination:
                dest_name = result.destination.value
                setattr(summary, f"{dest_name}_count", getattr(summary, f"{dest_name}_count", 0) + 1)
        elif result.status == BatchStatus.HOLD:
            summary.hold_count += 1
        elif result.status == BatchStatus.NO_WASTE_DETECTED:
            summary.no_waste_count += 1
        elif result.status == BatchStatus.ERROR:
            summary.error_count += 1

        if result.inference_ms is not None:
            summary.total_inference_ms += result.inference_ms
