"""
Integration tests for the full detection → decision pipeline.

These tests use mocked YOLO results to verify the end-to-end flow without
requiring ultralytics to be installed.
"""

from unittest.mock import Mock, patch

import numpy as np
import pytest

from ecosense_ai.decision import BatchDecisionEngine, DecisionConfig
from ecosense_ai.detection.detector import DetectorConfig, WasteDetector
from ecosense_ai.detection.preprocessor import ImagePreprocessor
from ecosense_ai.schemas import BatchStatus, SortingDestination


@pytest.fixture
def mock_yolo_results():
    """Factory for creating mock YOLO Results objects."""

    def _make_results(detections_data: list[tuple[int, float, list[float]]]):
        """
        Args:
            detections_data: list of (class_id, confidence, bbox_xyxy)
        """
        result = Mock()
        
        if not detections_data:
            result.boxes = None
            result.names = {}
            return [result]
        
        # Mock boxes attribute
        boxes = Mock()
        boxes.cls = [Mock(item=lambda c=detections_data[i][0]: c) 
                     for i in range(len(detections_data))]
        boxes.conf = [Mock(item=lambda c=detections_data[i][1]: c) 
                      for i in range(len(detections_data))]
        # Wrap bbox lists in Mock objects with tolist() method
        boxes.xyxy = [Mock(tolist=lambda b=detections_data[i][2]: b) 
                      for i in range(len(detections_data))]
        boxes.__len__ = Mock(return_value=len(detections_data))
        
        result.boxes = boxes
        # COCO class names (subset)
        result.names = {
            39: "bottle",
            46: "banana",
            42: "fork",
            40: "wine glass",
        }
        return [result]
    
    return _make_results


# ---------------------------------------------------------------------------
# End-to-end pipeline tests
# ---------------------------------------------------------------------------


def test_single_plastic_bottle_sorts_correctly(mock_yolo_results):
    """A single detected bottle should route to the plastic compartment."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Mock YOLO to detect one bottle with high confidence
    mock_results = mock_yolo_results([
        (39, 0.92, [100.0, 150.0, 300.0, 400.0])  # class 39 = bottle
    ])
    
    detector = WasteDetector(DetectorConfig(model_path="yolov8n.pt"))
    
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {39: "bottle"}
        detector._model = mock_model  # Mark as loaded
        
        detections, inference_ms = detector.detect(image)
    
    assert len(detections) == 1
    assert detections[0].label == "bottle"
    assert detections[0].confidence == 0.92
    
    # Pass to decision engine
    engine = BatchDecisionEngine(DecisionConfig(confidence_threshold=0.40))
    result = engine.decide(detections, inference_ms=inference_ms)
    
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.PLASTIC


def test_mixed_plastic_and_metal_routes_to_hold(mock_yolo_results):
    """Conflicting categories should return HOLD when no mixed destination is set."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    mock_results = mock_yolo_results([
        (39, 0.88, [50.0, 60.0, 150.0, 200.0]),   # bottle → plastic
        (42, 0.85, [200.0, 100.0, 250.0, 180.0]), # fork → metal
    ])
    
    detector = WasteDetector()
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {39: "bottle", 42: "fork"}
        detector._model = mock_model
        detections, _ = detector.detect(image)
    
    engine = BatchDecisionEngine()
    result = engine.decide(detections)
    
    assert result.status == BatchStatus.HOLD
    assert result.destination is None
    assert "Conflicting" in result.reason


def test_mixed_batch_with_configured_destination_sorts_to_mixed(mock_yolo_results):
    """When mixed_waste_destination is configured, conflicting batches route there."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    mock_results = mock_yolo_results([
        (39, 0.88, [50.0, 60.0, 150.0, 200.0]),   # bottle
        (46, 0.90, [200.0, 100.0, 300.0, 250.0]), # banana
    ])
    
    detector = WasteDetector()
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {39: "bottle", 46: "banana"}
        detector._model = mock_model
        detections, _ = detector.detect(image)
    
    # Configure mixed-waste destination
    config = DecisionConfig(
        confidence_threshold=0.40,
        mixed_waste_destination=SortingDestination.MIXED
    )
    engine = BatchDecisionEngine(config)
    result = engine.decide(detections)
    
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.MIXED


def test_all_low_confidence_detections_return_hold(mock_yolo_results):
    """When all detections are below threshold, batch should HOLD."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    mock_results = mock_yolo_results([
        (39, 0.15, [50.0, 60.0, 150.0, 200.0]),
        (46, 0.20, [200.0, 100.0, 300.0, 250.0]),
    ])
    
    detector = WasteDetector()
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {39: "bottle", 46: "banana"}
        detector._model = mock_model
        detections, _ = detector.detect(image)
    
    engine = BatchDecisionEngine(DecisionConfig(confidence_threshold=0.40))
    result = engine.decide(detections)
    
    assert result.status == BatchStatus.HOLD
    assert "below the confidence threshold" in result.reason


def test_no_detections_returns_no_waste_detected(mock_yolo_results):
    """Empty detection results should return NO_WASTE_DETECTED."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    mock_results = mock_yolo_results([])  # Empty
    
    detector = WasteDetector()
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {}
        detector._model = mock_model
        detections, _ = detector.detect(image)
    
    engine = BatchDecisionEngine()
    result = engine.decide(detections)
    
    assert result.status == BatchStatus.NO_WASTE_DETECTED
    assert len(result.detections) == 0


def test_preprocessor_validates_before_detection():
    """The preprocessor should reject invalid images before they reach the detector."""
    prep = ImagePreprocessor()
    
    # Too-small image
    tiny_image = np.zeros((16, 16, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match="too small"):
        prep.validate_array(tiny_image)
    
    # Empty array
    with pytest.raises(ValueError, match="empty"):
        prep.validate_array(np.array([]))


def test_batch_id_uniqueness():
    """Each batch result should have a unique ID."""
    engine = BatchDecisionEngine()
    
    result1 = engine.decide([])
    result2 = engine.decide([])
    
    assert result1.batch_id != result2.batch_id


def test_inference_time_recorded(mock_yolo_results):
    """Inference time should be captured and forwarded to the result."""
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    
    mock_results = mock_yolo_results([
        (39, 0.92, [100.0, 150.0, 300.0, 400.0])
    ])
    
    detector = WasteDetector()
    with patch.object(detector, "_model") as mock_model:
        mock_model.predict.return_value = mock_results
        mock_model.names = {39: "bottle"}
        detector._model = mock_model
        detections, inference_ms = detector.detect(image)
    
    assert inference_ms > 0
    
    engine = BatchDecisionEngine()
    result = engine.decide(detections, inference_ms=inference_ms)
    
    assert result.inference_ms == inference_ms
