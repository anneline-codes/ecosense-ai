"""
Tests for the COCO annotation loader (ecosense_ai.data.coco).

These tests use only standard-library facilities (json, tmp_path) so they
run without any ML dependencies installed.
"""

import json
import pytest

from ecosense_ai.data.coco import CocoDataset


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

MINIMAL_COCO = {
    "images": [
        {"id": 1, "file_name": "img1.jpg", "width": 640, "height": 480},
        {"id": 2, "file_name": "img2.jpg", "width": 320, "height": 240},
    ],
    "categories": [
        {"id": 1, "name": "bottle", "supercategory": "kitchen"},
        {"id": 2, "name": "banana", "supercategory": "food"},
    ],
    "annotations": [
        {"id": 10, "image_id": 1, "category_id": 1, "bbox": [10, 20, 100, 200]},
        {"id": 11, "image_id": 1, "category_id": 2, "bbox": [50, 60, 80, 90]},
        {"id": 12, "image_id": 2, "category_id": 1, "bbox": [5, 5, 50, 100]},
    ],
}


@pytest.fixture
def coco_file(tmp_path):
    p = tmp_path / "annotations.json"
    p.write_text(json.dumps(MINIMAL_COCO), encoding="utf-8")
    return p


@pytest.fixture
def dataset(coco_file):
    return CocoDataset(coco_file)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_load_succeeds(dataset):
    assert len(dataset) == 2


def test_image_ids(dataset):
    assert dataset.image_ids == [1, 2]


def test_category_names(dataset):
    assert set(dataset.category_names) == {"bottle", "banana"}


def test_get_image_returns_correct_meta(dataset):
    img = dataset.get_image(1)
    assert img["file_name"] == "img1.jpg"
    assert img["width"] == 640


def test_get_image_raises_for_missing_id(dataset):
    with pytest.raises(KeyError):
        dataset.get_image(999)


def test_get_annotations_returns_all_for_image(dataset):
    anns = dataset.get_annotations(1)
    assert len(anns) == 2


def test_get_annotations_returns_empty_for_unannotated_image(dataset):
    # Image 2 has one annotation; a non-existent image id should give []
    anns = dataset.get_annotations(999)
    assert anns == []


def test_get_category_name_known(dataset):
    assert dataset.get_category_name(1) == "bottle"


def test_get_category_name_unknown(dataset):
    assert dataset.get_category_name(999) == "unknown"


def test_iter_images_yields_all(dataset):
    pairs = list(dataset.iter_images())
    assert len(pairs) == 2
    image_ids = [img["id"] for img, _ in pairs]
    assert set(image_ids) == {1, 2}


def test_missing_file_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        CocoDataset(tmp_path / "nonexistent.json")


def test_empty_file_raises_value_error(tmp_path):
    p = tmp_path / "empty.json"
    p.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        CocoDataset(p)


def test_repr_contains_path(dataset, coco_file):
    # Compare just the filename to avoid OS-specific path separator differences
    assert coco_file.name in repr(dataset)
