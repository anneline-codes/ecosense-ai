"""
YOLOv8n waste detector.

Loads the pretrained YOLOv8n model and runs multi-object inference on a
single chamber image, returning structured Detection objects.

Model details
-------------
Name    : YOLOv8n (nano)
Source  : Ultralytics  https://github.com/ultralytics/ultralytics
License : AGPL-3.0
Input   : 640x640 RGB (Ultralytics handles resizing internally)
Labels  : 80 COCO classes
Weights : ~6 MB  (yolov8n.pt, auto-cached by Ultralytics)

COCO-label limitation
---------------------
YOLOv8n pretrained classes describe objects, not materials.  A detected
"bottle" cannot be confirmed as plastic or glass without fine-tuning.
The taxonomy maps "bottle" to WasteCategory.PLASTIC provisionally.
Re-evaluate during the evaluation phase with ground-truth images.
"""

from __future__ import annotations

import logging
import time

import numpy as np

from ecosense_ai.config.taxonomy import label_to_category
from ecosense_ai.schemas import Detection

logger = logging.getLogger(__name__)


from dataclasses import dataclass


@dataclass
class DetectorConfig:
    """Configuration for the YOLOv8n detector.

    Attributes
    ----------
    model_path:
        Ultralytics model name (e.g. "yolov8n.pt") or path to a local file.
        Auto-downloaded on first use when given a name string.
    confidence_threshold:
        Minimum score for a raw detection to be returned.
        A second threshold in DecisionConfig filters detections again at the
        batch level — both thresholds are intentional and serve different roles.
    iou_threshold:
        IoU threshold for non-maximum suppression.
    device:
        "cpu" for Raspberry Pi and development.  Set "cuda:0" only when a
        CUDA GPU is confirmed available.
    imgsz:
        Square input size (pixels) passed to Ultralytics.
    """

    model_path: str = "yolov8n.pt"
    confidence_threshold: float = 0.25
    iou_threshold: float = 0.45
    device: str = "cpu"
    imgsz: int = 640


class WasteDetector:
    """Pretrained YOLOv8n detector for the EcoSense chamber.

    The model is loaded lazily on the first call to detect() or explicitly
    via load().

    Parameters
    ----------
    config:
        Detector configuration.  Uses defaults if omitted.
    """

    def __init__(self, config: DetectorConfig | None = None) -> None:
        self.config = config or DetectorConfig()
        self._model = None  # loaded lazily

    # ------------------------------------------------------------------
    # Model management
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load model weights.  Safe to call multiple times (no-op after first load).

        Raises
        ------
        RuntimeError
            If the model cannot be loaded.
        """
        if self._model is not None:
            return
        try:
            from ultralytics import YOLO

            logger.info("Loading model: %s", self.config.model_path)
            self._model = YOLO(self.config.model_path)
            logger.info("Model loaded successfully")
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load model '{self.config.model_path}': {exc}"
            ) from exc

    def _ensure_loaded(self) -> None:
        if self._model is None:
            self.load()

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def detect(
        self, image: np.ndarray
    ) -> tuple[list[Detection], float]:
        """Run inference on a validated BGR numpy array.

        Parameters
        ----------
        image:
            Validated BGR numpy array from ImagePreprocessor.

        Returns
        -------
        detections : list[Detection]
            One entry per detected object above the confidence threshold.
        inference_ms : float
            Wall-clock inference time in milliseconds.

        Raises
        ------
        RuntimeError
            If inference fails for any reason.
        """
        self._ensure_loaded()

        t0 = time.perf_counter()
        try:
            results = self._model.predict(
                source=image,
                conf=self.config.confidence_threshold,
                iou=self.config.iou_threshold,
                device=self.config.device,
                imgsz=self.config.imgsz,
                verbose=False,
            )
        except Exception as exc:
            raise RuntimeError(f"Inference failed: {exc}") from exc
        inference_ms = (time.perf_counter() - t0) * 1000.0

        detections = self._parse_results(results)
        logger.debug(
            "Inference: %.1f ms, %d detection(s)", inference_ms, len(detections)
        )
        return detections, inference_ms

    # ------------------------------------------------------------------
    # Result parsing
    # ------------------------------------------------------------------

    def _parse_results(self, results) -> list[Detection]:
        """Convert Ultralytics Results objects to Detection schema instances."""
        detections: list[Detection] = []

        for result in results:
            if result.boxes is None:
                continue

            names: dict[int, str] = result.names  # class_id -> label string

            boxes = result.boxes
            for i in range(len(boxes)):
                class_id = int(boxes.cls[i].item())
                confidence = float(boxes.conf[i].item())
                # xyxy format: [x_min, y_min, x_max, y_max]
                bbox = boxes.xyxy[i].tolist()

                label = names.get(class_id, f"class_{class_id}")
                category = label_to_category(label)

                detections.append(
                    Detection(
                        label=label,
                        category=category,
                        confidence=confidence,
                        bbox=[round(c, 1) for c in bbox],
                    )
                )

        return detections

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def is_loaded(self) -> bool:
        """True if model weights are in memory."""
        return self._model is not None

    @property
    def model_labels(self) -> dict[int, str] | None:
        """The model's class-id-to-label mapping, or None if not loaded."""
        if self._model is None:
            return None
        return self._model.names
