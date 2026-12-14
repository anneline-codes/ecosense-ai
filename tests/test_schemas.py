"""
Tests for Pydantic schemas (ecosense_ai.schemas).
"""

import pytest
from pydantic import ValidationError

from ecosense_ai.schemas import (
    BatchResult,
    BatchStatus,
    Detection,
    SortingDestination,
    WasteCategory,
)


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def test_detection_valid():
    d = Detection(
        label="bottle",
        category=WasteCategory.PLASTIC,
        confidence=0.85,
        bbox=[10.0, 20.0, 110.0, 120.0],
    )
    assert d.confidence == 0.85


def test_detection_confidence_out_of_range():
    with pytest.raises(ValidationError):
        Detection(
            label="bottle",
            category=WasteCategory.PLASTIC,
            confidence=1.5,
            bbox=[0, 0, 10, 10],
        )


def test_detection_negative_bbox_rejected():
    with pytest.raises(ValidationError):
        Detection(
            label="bottle",
            category=WasteCategory.PLASTIC,
            confidence=0.5,
            bbox=[-1.0, 0.0, 100.0, 100.0],
        )


def test_detection_bbox_wrong_length():
    with pytest.raises(ValidationError):
        Detection(
            label="bottle",
            category=WasteCategory.PLASTIC,
            confidence=0.5,
            bbox=[0.0, 0.0, 100.0],  # only 3 elements
        )


# ---------------------------------------------------------------------------
# BatchResult
# ---------------------------------------------------------------------------

def test_batch_result_sort_requires_destination():
    with pytest.raises(ValidationError):
        BatchResult(
            status=BatchStatus.SORT,
            destination=None,  # must be set for SORT
            reason="test",
        )


def test_batch_result_hold_allows_no_destination():
    r = BatchResult(
        status=BatchStatus.HOLD,
        destination=None,
        reason="conflicting",
    )
    assert r.destination is None


def test_batch_result_auto_batch_id():
    r = BatchResult(status=BatchStatus.HOLD, reason="test")
    assert len(r.batch_id) > 0


def test_batch_result_sort_valid():
    r = BatchResult(
        status=BatchStatus.SORT,
        destination=SortingDestination.PLASTIC,
        reason="all plastic",
    )
    assert r.destination == SortingDestination.PLASTIC
