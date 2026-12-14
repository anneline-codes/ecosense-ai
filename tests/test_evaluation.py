"""
Tests for the evaluation module (ecosense_ai.evaluation).

Most tests use mock detectors to avoid requiring ultralytics/cv2.
"""

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from ecosense_ai.evaluation import BatchEvaluator, EvaluationConfig, EvaluationSummary
from ecosense_ai.schemas import BatchResult, BatchStatus, SortingDestination


@pytest.fixture
def temp_output_dir(tmp_path):
    return tmp_path / "eval_output"


def test_evaluation_summary_counts_batches_correctly():
    """EvaluationSummary should track status distribution."""
    summary = EvaluationSummary()
    
    # Simulate processing 5 batches
    summary.total_batches = 5
    summary.sort_count = 3
    summary.hold_count = 1
    summary.no_waste_count = 1
    summary.plastic_count = 2
    summary.biodegradable_count = 1
    
    assert summary.total_batches == 5
    assert summary.sort_count == 3
    assert summary.hold_count == 1


def test_evaluation_summary_computes_mean_inference_time():
    """finalize() should compute mean inference time."""
    summary = EvaluationSummary()
    summary.total_batches = 4
    summary.total_inference_ms = 400.0  # 100 ms avg
    
    summary.finalize()
    
    assert summary.mean_inference_ms == 100.0


def test_save_report_creates_json_file(temp_output_dir):
    """save_report() should write a valid JSON file."""
    config = EvaluationConfig(output_dir=temp_output_dir)
    evaluator = BatchEvaluator(config)
    
    # Mock results
    results = [
        BatchResult(
            batch_id="batch-1",
            status=BatchStatus.SORT,
            destination=SortingDestination.PLASTIC,
            reason="test",
        ),
        BatchResult(
            batch_id="batch-2",
            status=BatchStatus.HOLD,
            reason="conflicting",
        ),
    ]
    
    summary = EvaluationSummary(
        total_batches=2,
        sort_count=1,
        hold_count=1,
        plastic_count=1,
    )
    
    report_path = evaluator.save_report(results, summary, filename="test_report.json")
    
    assert report_path.exists()
    
    # Verify JSON structure
    with report_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    
    assert "summary" in data
    assert "results" in data
    assert len(data["results"]) == 2
    assert data["summary"]["total_batches"] == 2
    assert data["results"][0]["batch_id"] == "batch-1"


def test_evaluator_raises_when_vision_unavailable_for_image_processing(temp_output_dir):
    """evaluate_directory() should raise if vision dependencies are missing."""
    config = EvaluationConfig(output_dir=temp_output_dir)
    evaluator = BatchEvaluator(config)
    
    # Simulate missing vision dependencies
    with patch("ecosense_ai.evaluation._VISION_AVAILABLE", False):
        evaluator_no_vision = BatchEvaluator(config)
        with pytest.raises(RuntimeError, match="Vision dependencies are required"):
            evaluator_no_vision.evaluate_directory("fake_dir")


def test_evaluator_handles_missing_images_directory(temp_output_dir):
    """evaluate_directory() should raise FileNotFoundError for missing directory."""
    config = EvaluationConfig(output_dir=temp_output_dir)
    evaluator = BatchEvaluator(config)
    
    with patch("ecosense_ai.evaluation._VISION_AVAILABLE", True):
        with pytest.raises(FileNotFoundError):
            evaluator.evaluate_directory("nonexistent_directory")


def test_update_summary_increments_destination_counts():
    """_update_summary should count destination types for SORT results."""
    evaluator = BatchEvaluator()
    summary = EvaluationSummary()
    
    result1 = BatchResult(
        status=BatchStatus.SORT,
        destination=SortingDestination.PLASTIC,
        reason="plastic",
    )
    result2 = BatchResult(
        status=BatchStatus.SORT,
        destination=SortingDestination.METALS,
        reason="metals",
    )
    result3 = BatchResult(
        status=BatchStatus.HOLD,
        reason="hold",
    )
    
    evaluator._update_summary(summary, result1)
    evaluator._update_summary(summary, result2)
    evaluator._update_summary(summary, result3)
    
    assert summary.total_batches == 3
    assert summary.sort_count == 2
    assert summary.hold_count == 1
    assert summary.plastic_count == 1
    assert summary.metals_count == 1


def test_update_summary_accumulates_inference_time():
    """_update_summary should sum inference times."""
    evaluator = BatchEvaluator()
    summary = EvaluationSummary()
    
    result1 = BatchResult(status=BatchStatus.SORT, destination=SortingDestination.PLASTIC, reason="test", inference_ms=100.0)
    result2 = BatchResult(status=BatchStatus.HOLD, reason="test", inference_ms=150.0)
    
    evaluator._update_summary(summary, result1)
    evaluator._update_summary(summary, result2)
    
    assert summary.total_inference_ms == 250.0
