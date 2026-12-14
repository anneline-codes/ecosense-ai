"""
Tests for the image preprocessor (ecosense_ai.detection.preprocessor).

Most tests require only numpy.  The load_from_file tests additionally require
OpenCV (cv2); they are skipped automatically when cv2 is not installed.
"""

import importlib

import numpy as np
import pytest

cv2_available = importlib.util.find_spec("cv2") is not None

from ecosense_ai.detection.preprocessor import ImagePreprocessor


@pytest.fixture
def prep():
    return ImagePreprocessor()


def valid_bgr_image():
    return np.zeros((480, 640, 3), dtype=np.uint8)


# ---------------------------------------------------------------------------
# validate_array
# ---------------------------------------------------------------------------

def test_valid_bgr_array_passes(prep):
    img = valid_bgr_image()
    result = prep.validate_array(img)
    assert result.shape == img.shape


def test_valid_grayscale_array_passes(prep):
    img = np.zeros((480, 640), dtype=np.uint8)
    result = prep.validate_array(img)
    assert result.ndim == 2


def test_non_array_raises_type_error(prep):
    with pytest.raises(TypeError):
        prep.validate_array([[1, 2], [3, 4]])


def test_empty_array_raises_value_error(prep):
    with pytest.raises(ValueError):
        prep.validate_array(np.array([]))


def test_4d_array_raises_value_error(prep):
    with pytest.raises(ValueError):
        prep.validate_array(np.zeros((1, 480, 640, 3)))


def test_too_small_image_raises_value_error(prep):
    img = np.zeros((16, 16, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="too small"):
        prep.validate_array(img)


# ---------------------------------------------------------------------------
# load_from_file
# ---------------------------------------------------------------------------

def test_load_missing_file_raises_file_not_found(prep, tmp_path):
    with pytest.raises(FileNotFoundError):
        prep.load_from_file(tmp_path / "ghost.jpg")


@pytest.mark.skipif(not cv2_available, reason="cv2 not installed")
def test_load_invalid_file_raises_value_error(prep, tmp_path):
    bad = tmp_path / "bad.jpg"
    bad.write_bytes(b"not an image at all")
    with pytest.raises(ValueError, match="could not decode"):
        prep.load_from_file(bad)


@pytest.mark.skipif(not cv2_available, reason="cv2 not installed")
def test_load_valid_image_file(prep, tmp_path):
    import cv2
    img = valid_bgr_image()
    p = tmp_path / "test.jpg"
    cv2.imwrite(str(p), img)
    result = prep.load_from_file(p)
    assert isinstance(result, np.ndarray)
    assert result.shape[2] == 3


# ---------------------------------------------------------------------------
# load_from_camera_frame
# ---------------------------------------------------------------------------

def test_camera_frame_valid(prep):
    frame = valid_bgr_image()
    result = prep.load_from_camera_frame(frame)
    assert result.shape == frame.shape
