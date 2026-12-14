"""
Tests for the taxonomy configuration (ecosense_ai.config.taxonomy).
"""

from ecosense_ai.config.taxonomy import category_to_destination, label_to_category
from ecosense_ai.schemas import SortingDestination, WasteCategory


def test_known_label_maps_to_category():
    assert label_to_category("bottle") == WasteCategory.PLASTIC
    assert label_to_category("banana") == WasteCategory.BIODEGRADABLE
    assert label_to_category("knife") == WasteCategory.METAL
    assert label_to_category("wine glass") == WasteCategory.GLASS


def test_unknown_label_returns_unknown():
    assert label_to_category("spaceship") == WasteCategory.UNKNOWN
    assert label_to_category("") == WasteCategory.UNKNOWN


def test_label_lookup_is_case_insensitive():
    assert label_to_category("BOTTLE") == WasteCategory.PLASTIC
    assert label_to_category("Banana") == WasteCategory.BIODEGRADABLE


def test_category_to_destination_plastic():
    assert category_to_destination(WasteCategory.PLASTIC) == SortingDestination.PLASTIC


def test_category_to_destination_metal():
    assert category_to_destination(WasteCategory.METAL) == SortingDestination.METALS


def test_category_to_destination_biodegradable():
    assert (
        category_to_destination(WasteCategory.BIODEGRADABLE)
        == SortingDestination.BIODEGRADABLE
    )


def test_category_to_destination_unknown_returns_none():
    assert category_to_destination(WasteCategory.UNKNOWN) is None
    assert category_to_destination(WasteCategory.TEXTILE) is None


def test_category_to_destination_glass_routes_to_mixed():
    # Glass has no dedicated compartment yet
    assert category_to_destination(WasteCategory.GLASS) == SortingDestination.MIXED
