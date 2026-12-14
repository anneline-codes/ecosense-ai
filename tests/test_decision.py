"""
Tests for the BatchDecisionEngine (ecosense_ai.decision).

Covers all decision paths: no detections, low confidence, unknown categories,
conflicting destinations, single destination, and mixed-waste destination.
"""

import pytest

from ecosense_ai.decision import BatchDecisionEngine, DecisionConfig
from ecosense_ai.schemas import (
    BatchStatus,
    Detection,
    SortingDestination,
    WasteCategory,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_detection(
    label: str,
    category: WasteCategory,
    confidence: float,
    bbox: list[float] | None = None,
) -> Detection:
    return Detection(
        label=label,
        category=category,
        confidence=confidence,
        bbox=bbox or [0.0, 0.0, 100.0, 100.0],
    )


PLASTIC_DET = make_detection("bottle", WasteCategory.PLASTIC, 0.90)
METAL_DET   = make_detection("knife",  WasteCategory.METAL,   0.85)
BIO_DET     = make_detection("banana", WasteCategory.BIODEGRADABLE, 0.80)
UNKNOWN_DET = make_detection("zebra",  WasteCategory.UNKNOWN,  0.75)
LOW_DET     = make_detection("bottle", WasteCategory.PLASTIC,  0.10)


# ---------------------------------------------------------------------------
# Tests — no detections
# ---------------------------------------------------------------------------

def test_no_detections_returns_no_waste_detected():
    engine = BatchDecisionEngine()
    result = engine.decide([])
    assert result.status == BatchStatus.NO_WASTE_DETECTED
    assert result.destination is None


# ---------------------------------------------------------------------------
# Tests — low confidence
# ---------------------------------------------------------------------------

def test_all_below_threshold_returns_hold():
    engine = BatchDecisionEngine(DecisionConfig(confidence_threshold=0.50))
    result = engine.decide([LOW_DET])
    assert result.status == BatchStatus.HOLD
    assert result.destination is None


def test_mixed_confidence_keeps_above_threshold():
    high = make_detection("bottle", WasteCategory.PLASTIC, 0.90)
    low  = make_detection("bottle", WasteCategory.PLASTIC, 0.10)
    engine = BatchDecisionEngine(DecisionConfig(confidence_threshold=0.50))
    result = engine.decide([high, low])
    # One accepted detection maps to plastic
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.PLASTIC


# ---------------------------------------------------------------------------
# Tests — unknown categories
# ---------------------------------------------------------------------------

def test_all_unknown_returns_hold():
    engine = BatchDecisionEngine()
    result = engine.decide([UNKNOWN_DET])
    assert result.status == BatchStatus.HOLD


# ---------------------------------------------------------------------------
# Tests — single-destination sort
# ---------------------------------------------------------------------------

def test_single_plastic_sorts_to_plastic():
    engine = BatchDecisionEngine()
    result = engine.decide([PLASTIC_DET])
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.PLASTIC


def test_single_metal_sorts_to_metals():
    engine = BatchDecisionEngine()
    result = engine.decide([METAL_DET])
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.METALS


def test_single_biodegradable_sorts_to_biodegradable():
    engine = BatchDecisionEngine()
    result = engine.decide([BIO_DET])
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.BIODEGRADABLE


def test_multiple_same_category_sorts_correctly():
    d1 = make_detection("bottle", WasteCategory.PLASTIC, 0.88)
    d2 = make_detection("bottle", WasteCategory.PLASTIC, 0.72)
    engine = BatchDecisionEngine()
    result = engine.decide([d1, d2])
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.PLASTIC


# ---------------------------------------------------------------------------
# Tests — conflicting destinations
# ---------------------------------------------------------------------------

def test_conflicting_batch_without_mixed_dest_returns_hold():
    engine = BatchDecisionEngine()
    result = engine.decide([PLASTIC_DET, METAL_DET])
    assert result.status == BatchStatus.HOLD
    assert result.destination is None


def test_conflicting_batch_with_mixed_dest_returns_sort():
    cfg = DecisionConfig(mixed_waste_destination=SortingDestination.MIXED)
    engine = BatchDecisionEngine(cfg)
    result = engine.decide([PLASTIC_DET, METAL_DET])
    assert result.status == BatchStatus.SORT
    assert result.destination == SortingDestination.MIXED


# ---------------------------------------------------------------------------
# Tests — batch_id propagation
# ---------------------------------------------------------------------------

def test_custom_batch_id_is_preserved():
    engine = BatchDecisionEngine()
    result = engine.decide([], batch_id="batch-test-001")
    assert result.batch_id == "batch-test-001"


def test_auto_batch_id_is_generated_when_omitted():
    engine = BatchDecisionEngine()
    result = engine.decide([])
    assert result.batch_id  # non-empty string


# ---------------------------------------------------------------------------
# Tests — inference_ms forwarding
# ---------------------------------------------------------------------------

def test_inference_ms_is_forwarded():
    engine = BatchDecisionEngine()
    result = engine.decide([], inference_ms=42.5)
    assert result.inference_ms == 42.5


# ---------------------------------------------------------------------------
# Tests — DecisionConfig validation
# ---------------------------------------------------------------------------

def test_invalid_confidence_threshold_raises():
    with pytest.raises(ValueError):
        DecisionConfig(confidence_threshold=0.0)

    with pytest.raises(ValueError):
        DecisionConfig(confidence_threshold=1.5)
