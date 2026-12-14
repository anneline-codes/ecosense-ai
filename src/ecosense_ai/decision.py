"""
Batch Decision Engine.

Consumes a list of ``Detection`` objects produced by the detector and resolves
the entire batch to exactly one ``BatchResult``.

The engine never guesses.  When the evidence is insufficient, mixed, or
conflicting it returns a HOLD decision rather than forcing a compartment.

Decision logic (in evaluation order)
--------------------------------------
1. No detections at all                     → NO_WASTE_DETECTED
2. All detections below confidence threshold → HOLD  (low confidence)
3. All accepted detections map to UNKNOWN   → HOLD  (unrecognised waste)
4. Accepted detections map to multiple
   distinct destinations                    → HOLD  (conflicting batch)
   Unless a mixed_waste_destination is
   explicitly configured, in which case    → SORT  to that destination
5. All accepted detections map to the
   same destination                         → SORT  to that destination
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from ecosense_ai.config.taxonomy import category_to_destination
from ecosense_ai.schemas import (
    BatchResult,
    BatchStatus,
    Detection,
    SortingDestination,
    WasteCategory,
)


# ---------------------------------------------------------------------------
# Engine configuration
# ---------------------------------------------------------------------------


@dataclass
class DecisionConfig:
    """Tunable parameters for the batch decision engine.

    Attributes
    ----------
    confidence_threshold:
        Detections below this score are discarded before analysis.
        Default 0.40 — conservative starting point; evaluate and adjust once
        ground-truth images are available.
    mixed_waste_destination:
        When set, conflicting batches are routed here instead of HOLD.
        Must be ``None`` until explicitly confirmed by the project owner.
    """

    confidence_threshold: float = 0.40
    mixed_waste_destination: SortingDestination | None = None

    def __post_init__(self) -> None:
        if not (0.0 < self.confidence_threshold <= 1.0):
            raise ValueError(
                f"confidence_threshold must be in (0, 1], "
                f"got {self.confidence_threshold}"
            )


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


class BatchDecisionEngine:
    """Resolves a list of detections into a single batch sorting decision."""

    def __init__(self, config: DecisionConfig | None = None) -> None:
        self.config = config or DecisionConfig()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def decide(
        self,
        detections: list[Detection],
        batch_id: str | None = None,
        inference_ms: float | None = None,
    ) -> BatchResult:
        """Analyse *detections* and return a ``BatchResult``.

        Parameters
        ----------
        detections:
            All detections produced by the object detector for this batch.
        batch_id:
            Optional caller-supplied identifier.  A UUID is generated when
            omitted.
        inference_ms:
            Wall-clock model inference time, forwarded into the result.
        """
        bid = batch_id or str(uuid.uuid4())

        # --- Step 1: empty detection list -----------------------------------
        if not detections:
            return BatchResult(
                batch_id=bid,
                status=BatchStatus.NO_WASTE_DETECTED,
                destination=None,
                detections=[],
                reason="No objects were detected in the chamber image",
                inference_ms=inference_ms,
            )

        # --- Step 2: filter by confidence threshold -------------------------
        accepted = [
            d
            for d in detections
            if d.confidence >= self.config.confidence_threshold
        ]

        if not accepted:
            return BatchResult(
                batch_id=bid,
                status=BatchStatus.HOLD,
                destination=None,
                detections=detections,
                reason=(
                    f"All {len(detections)} detection(s) fell below the "
                    f"confidence threshold ({self.config.confidence_threshold:.2f})"
                ),
                inference_ms=inference_ms,
            )

        # --- Step 3: resolve destinations for accepted detections -----------
        destinations: set[SortingDestination] = set()
        unroutable: list[Detection] = []

        for det in accepted:
            if det.category == WasteCategory.UNKNOWN:
                unroutable.append(det)
                continue
            dest = category_to_destination(det.category)
            if dest is None:
                unroutable.append(det)
            else:
                destinations.add(dest)

        # All accepted detections were unroutable / unknown
        if not destinations:
            return BatchResult(
                batch_id=bid,
                status=BatchStatus.HOLD,
                destination=None,
                detections=accepted,
                reason=(
                    f"None of the {len(accepted)} accepted detection(s) could "
                    "be mapped to a configured sorting destination"
                ),
                inference_ms=inference_ms,
            )

        # --- Step 4: check for conflicts ------------------------------------
        if len(destinations) > 1:
            if self.config.mixed_waste_destination is not None:
                return BatchResult(
                    batch_id=bid,
                    status=BatchStatus.SORT,
                    destination=self.config.mixed_waste_destination,
                    detections=accepted,
                    reason=(
                        f"Mixed batch ({len(destinations)} destination(s) "
                        f"detected) routed to configured mixed-waste destination"
                    ),
                    inference_ms=inference_ms,
                )
            return BatchResult(
                batch_id=bid,
                status=BatchStatus.HOLD,
                destination=None,
                detections=accepted,
                reason=(
                    f"Conflicting destinations detected: "
                    f"{', '.join(d.value for d in sorted(destinations, key=lambda x: x.value))}. "
                    "No mixed-waste destination is configured"
                ),
                inference_ms=inference_ms,
            )

        # --- Step 5: single destination — sort ------------------------------
        destination = next(iter(destinations))
        reason_parts = [
            f"All routable detection(s) map to '{destination.value}'"
        ]
        if unroutable:
            reason_parts.append(
                f"{len(unroutable)} detection(s) were unroutable and ignored"
            )
        return BatchResult(
            batch_id=bid,
            status=BatchStatus.SORT,
            destination=destination,
            detections=accepted,
            reason=". ".join(reason_parts),
            inference_ms=inference_ms,
        )
