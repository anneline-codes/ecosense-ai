"""
Image preprocessor.

Validates and prepares images before they are passed to the detection model.
Keeps image I/O logic separate from model inference so either component can
be replaced independently.

The preprocessor intentionally does NOT apply aggressive transformations
(histogram equalisation, sharpening, etc.) that could reduce detection quality
on the pretrained model.  Resizing is handled by Ultralytics internally, so
this module's main job is validation and safe loading.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Union

try:
    import cv2
    _CV2_AVAILABLE = True
except ImportError:  # pragma: no cover
    cv2 = None  # type: ignore[assignment]
    _CV2_AVAILABLE = False

import numpy as np

logger = logging.getLogger(__name__)

# Minimum acceptable image dimensions (pixels)
MIN_WIDTH = 32
MIN_HEIGHT = 32


class ImagePreprocessor:
    """Validates and loads images for the EcoSense detector.

    Usage
    -----
    >>> prep = ImagePreprocessor()
    >>> frame = prep.load_from_file("chamber.jpg")
    >>> # or
    >>> frame = prep.validate_array(raw_numpy_array)
    """

    def load_from_file(self, path: Union[str, Path]) -> np.ndarray:
        """Load an image from *path* and validate it.

        Returns a BGR ``numpy.ndarray`` as expected by OpenCV / Ultralytics.

        Raises
        ------
        FileNotFoundError
            If the path does not exist.
        ImportError
            If OpenCV (cv2) is not installed.
        ValueError
            If the image cannot be decoded or is too small.
        """
        p = Path(path)
        # Check existence first — this should raise even without cv2 installed.
        if not p.exists():
            raise FileNotFoundError(f"Image file not found: {p}")

        if not _CV2_AVAILABLE:
            raise ImportError(
                "opencv-python-headless is required for file loading. "
                "Install it with: pip install opencv-python-headless"
            )

        image = cv2.imread(str(p))
        if image is None:
            raise ValueError(
                f"OpenCV could not decode the image at {p}. "
                "The file may be corrupted or in an unsupported format."
            )

        return self.validate_array(image)

    def validate_array(self, image: np.ndarray) -> np.ndarray:
        """Validate a raw image array.

        Parameters
        ----------
        image:
            A BGR or grayscale numpy array.

        Returns
        -------
        np.ndarray
            The same array, unchanged, if it passes all checks.

        Raises
        ------
        TypeError
            If *image* is not a numpy ndarray.
        ValueError
            If the array is empty, has wrong number of dimensions, or is
            smaller than the minimum accepted size.
        """
        if not isinstance(image, np.ndarray):
            raise TypeError(
                f"Expected a numpy ndarray, got {type(image).__name__}"
            )
        if image.size == 0:
            raise ValueError("Image array is empty")
        if image.ndim not in (2, 3):
            raise ValueError(
                f"Image must be 2-D (grayscale) or 3-D (colour), "
                f"got {image.ndim}-D array"
            )

        h, w = image.shape[:2]
        if w < MIN_WIDTH or h < MIN_HEIGHT:
            raise ValueError(
                f"Image is too small: {w}×{h}. "
                f"Minimum acceptable size is {MIN_WIDTH}×{MIN_HEIGHT}."
            )

        logger.debug("Image validated: %dx%d, ndim=%d", w, h, image.ndim)
        return image

    def load_from_camera_frame(self, frame: np.ndarray) -> np.ndarray:
        """Thin wrapper around ``validate_array`` for camera-sourced frames.

        Exists so callers can make their intent clear without caring whether
        the frame came from a file or a live camera.
        """
        return self.validate_array(frame)
