"""Detection sub-package: image preprocessing and YOLOv8n object detector."""

from ecosense_ai.detection.detector import WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor

__all__ = ["WasteDetector", "ImagePreprocessor"]
