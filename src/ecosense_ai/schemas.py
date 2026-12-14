"""
Pydantic schemas shared across all EcoSense AI components.

These are the canonical data contracts between the detector, the batch decision
engine, and the output/API layer.  External consumers (e.g. the sorting
controller) should depend on these schemas only.
"""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class WasteCategory(str, Enum):
    """Material-level waste categories used by EcoSense.

    These are intentionally separate from sorting destinations so that the
    same category can be routed to different compartments depending on the
    physical configuration.
    """

    PLASTIC = "plastic"
    METAL = "metal"
    BIODEGRADABLE = "biodegradable"
    PAPER = "paper"
    CARDBOARD = "cardboard"
    GLASS = "glass"
    TEXTILE = "textile"
    OTHER = "other"
    UNKNOWN = "unknown"


class SortingDestination(str, Enum):
    """Physical compartment destinations available on the EcoSense machine.

    ``MIXED`` is the safe fallback for uncertain or conflicting batches.
    ``HOLD`` means the batch cannot be sorted and requires human intervention.
    """

    PLASTIC = "plastic"
    METALS = "metals"
    BIODEGRADABLE = "biodegradable"
    MIXED = "mixed"
    HOLD = "hold"


class BatchStatus(str, Enum):
    """High-level outcome of a batch analysis."""

    SORT = "SORT"
    HOLD = "HOLD"
    NO_WASTE_DETECTED = "NO_WASTE_DETECTED"
    ERROR = "ERROR"


# ---------------------------------------------------------------------------
# Detection schema
# ---------------------------------------------------------------------------


class Detection(BaseModel):
    """A single object detected in the chamber image."""

    label: str = Field(..., description="Raw label returned by the detection model")
    category: WasteCategory = Field(
        ..., description="EcoSense waste category mapped from the raw label"
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Detection confidence in [0, 1]"
    )
    bbox: list[float] = Field(
        ...,
        min_length=4,
        max_length=4,
        description="Bounding box [x_min, y_min, x_max, y_max] in pixel coordinates",
    )

    @field_validator("bbox")
    @classmethod
    def bbox_non_negative(cls, v: list[float]) -> list[float]:
        if any(c < 0 for c in v):
            raise ValueError("Bounding-box coordinates must be non-negative")
        return v


# ---------------------------------------------------------------------------
# Batch response schema
# ---------------------------------------------------------------------------


class BatchResult(BaseModel):
    """Complete result returned after analysing one batch of waste."""

    batch_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique identifier for this batch; prevents duplicate actuation",
    )
    status: BatchStatus
    destination: Optional[SortingDestination] = Field(
        default=None,
        description="Target compartment when status is SORT; None otherwise",
    )
    detections: list[Detection] = Field(default_factory=list)
    reason: str = Field(
        ..., description="Human-readable explanation of the batch decision"
    )
    inference_ms: Optional[float] = Field(
        default=None, description="Wall-clock inference time in milliseconds"
    )

    @field_validator("destination")
    @classmethod
    def destination_required_for_sort(
        cls, v: Optional[SortingDestination], info
    ) -> Optional[SortingDestination]:
        # Access the already-validated status field
        status = info.data.get("status")
        if status == BatchStatus.SORT and v is None:
            raise ValueError("destination must be set when status is SORT")
        return v
