"""
Configurable taxonomy: maps COCO/model label strings to EcoSense waste
categories, and waste categories to physical sorting destinations.

Design rules
------------
* All mappings live here, not scattered through detection or decision code.
* A label that is not listed maps to ``WasteCategory.UNKNOWN``.
* A category that is not listed in CATEGORY_TO_DESTINATION means the system
  cannot route it to a confirmed compartment; the decision engine treats this
  as a conflicting / unknown entry and falls back to HOLD.

COCO-label mapping limitations
--------------------------------
COCO does not distinguish plastic from glass bottles at the label level.
``bottle`` is therefore mapped to ``WasteCategory.PLASTIC`` as a provisional
default because plastic bottles are far more common in public-space waste in
Rwanda.  This introduces a known false-mapping risk for glass bottles.
The limitation is documented here and must be re-evaluated once ground-truth
evaluation images are available.

``wine glass`` is mapped to GLASS because it is unambiguously glass.

The mapping for ``cup`` is intentionally omitted: cups can be paper, plastic,
or ceramic and the model cannot distinguish them, so they fall back to UNKNOWN.
"""

from __future__ import annotations

from ecosense_ai.schemas import SortingDestination, WasteCategory

# ---------------------------------------------------------------------------
# COCO label  →  EcoSense waste category
# ---------------------------------------------------------------------------
# Only labels that can be reasonably associated with a waste category are
# listed.  Every other COCO label resolves to UNKNOWN at runtime.

LABEL_TO_CATEGORY: dict[str, WasteCategory] = {
    # --- Plastic (provisional — bottle may be glass, see module docstring) ---
    "bottle": WasteCategory.PLASTIC,
    "plastic bag": WasteCategory.PLASTIC,
    # --- Glass ---
    "wine glass": WasteCategory.GLASS,
    # --- Metal ---
    "fork": WasteCategory.METAL,
    "knife": WasteCategory.METAL,
    "spoon": WasteCategory.METAL,
    # --- Biodegradable / Food organic ---
    "banana": WasteCategory.BIODEGRADABLE,
    "apple": WasteCategory.BIODEGRADABLE,
    "orange": WasteCategory.BIODEGRADABLE,
    "broccoli": WasteCategory.BIODEGRADABLE,
    "carrot": WasteCategory.BIODEGRADABLE,
    "hot dog": WasteCategory.BIODEGRADABLE,
    "pizza": WasteCategory.BIODEGRADABLE,
    "donut": WasteCategory.BIODEGRADABLE,
    "cake": WasteCategory.BIODEGRADABLE,
    "sandwich": WasteCategory.BIODEGRADABLE,
    "bowl": WasteCategory.BIODEGRADABLE,  # commonly used for food scraps
    # --- Paper / Cardboard ---
    "book": WasteCategory.PAPER,
    "newspaper": WasteCategory.PAPER,
    # Note: paper and cardboard share a physical destination in the current
    # compartment config (see CATEGORY_TO_DESTINATION below).
}


# ---------------------------------------------------------------------------
# EcoSense waste category  →  physical sorting destination
# ---------------------------------------------------------------------------
# Categories not listed here cannot be routed to a confirmed compartment.
# The decision engine will treat unroutable categories as conflicting.

CATEGORY_TO_DESTINATION: dict[WasteCategory, SortingDestination] = {
    WasteCategory.PLASTIC: SortingDestination.PLASTIC,
    WasteCategory.METAL: SortingDestination.METALS,
    WasteCategory.BIODEGRADABLE: SortingDestination.BIODEGRADABLE,
    # Paper and cardboard go to MIXED until a dedicated compartment is added.
    WasteCategory.PAPER: SortingDestination.MIXED,
    WasteCategory.CARDBOARD: SortingDestination.MIXED,
    # Glass has no dedicated compartment yet — route to MIXED.
    WasteCategory.GLASS: SortingDestination.MIXED,
    # Textile and Other have no defined destination.
    # (Intentionally not listed — will fall through to HOLD.)
}


def label_to_category(label: str) -> WasteCategory:
    """Return the waste category for a raw model label.

    Performs a case-insensitive lookup.  Returns ``WasteCategory.UNKNOWN``
    for any label not present in ``LABEL_TO_CATEGORY``.
    """
    return LABEL_TO_CATEGORY.get(label.lower().strip(), WasteCategory.UNKNOWN)


def category_to_destination(
    category: WasteCategory,
) -> SortingDestination | None:
    """Return the sorting destination for a waste category, or ``None``.

    ``None`` means the category has no configured destination; the batch
    decision engine must treat this as an unroutable item.
    """
    return CATEGORY_TO_DESTINATION.get(category)
