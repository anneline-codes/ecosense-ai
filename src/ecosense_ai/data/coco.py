"""
COCO annotation loader.

Provides lightweight access to COCO-format JSON annotation files for
evaluation purposes.  Does NOT depend on ``pycocotools``; that optional
dependency is only required when computing mAP metrics.

The loader supports:
- Reading image metadata and category definitions.
- Looking up ground-truth annotations by image ID.
- Iterating over all images with their annotations.

This module is intentionally separate from the detection pipeline so that
the evaluation workflow can operate without a live camera or model.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data classes (plain dicts are used for flexibility; pydantic would add
# a hard dependency and slow down large annotation file loading)
# ---------------------------------------------------------------------------

ImageMeta = dict[str, Any]   # keys: id, file_name, width, height, ...
Annotation = dict[str, Any]  # keys: id, image_id, category_id, bbox, ...
Category = dict[str, Any]    # keys: id, name, supercategory


class CocoDataset:
    """Minimal read-only wrapper around a COCO-format annotation file.

    Parameters
    ----------
    annotation_path:
        Path to a COCO JSON file (e.g. ``instances_val2017.json``).
    """

    def __init__(self, annotation_path: str | Path) -> None:
        self._path = Path(annotation_path)
        if not self._path.exists():
            raise FileNotFoundError(
                f"COCO annotation file not found: {self._path}"
            )
        if self._path.stat().st_size == 0:
            raise ValueError(
                f"COCO annotation file is empty: {self._path}"
            )

        logger.debug("Loading COCO annotations from %s", self._path)
        with self._path.open("r", encoding="utf-8") as fh:
            data: dict[str, Any] = json.load(fh)

        self._images: dict[int, ImageMeta] = {
            img["id"]: img for img in data.get("images", [])
        }
        self._categories: dict[int, Category] = {
            cat["id"]: cat for cat in data.get("categories", [])
        }

        # Build image_id → list[Annotation] index
        self._annotations: dict[int, list[Annotation]] = {}
        for ann in data.get("annotations", []):
            img_id: int = ann["image_id"]
            self._annotations.setdefault(img_id, []).append(ann)

        logger.info(
            "Loaded COCO dataset: %d images, %d categories, %d annotations",
            len(self._images),
            len(self._categories),
            sum(len(v) for v in self._annotations.values()),
        )

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def image_ids(self) -> list[int]:
        """Sorted list of all image IDs in the dataset."""
        return sorted(self._images.keys())

    @property
    def category_names(self) -> list[str]:
        """Sorted list of category names."""
        return sorted(cat["name"] for cat in self._categories.values())

    # ------------------------------------------------------------------
    # Lookup helpers
    # ------------------------------------------------------------------

    def get_image(self, image_id: int) -> ImageMeta:
        """Return image metadata for *image_id*.

        Raises ``KeyError`` if the ID does not exist.
        """
        if image_id not in self._images:
            raise KeyError(f"Image ID {image_id} not found in dataset")
        return self._images[image_id]

    def get_annotations(self, image_id: int) -> list[Annotation]:
        """Return all annotations for *image_id* (empty list if none)."""
        return self._annotations.get(image_id, [])

    def get_category_name(self, category_id: int) -> str:
        """Return the name for a category ID.

        Returns ``"unknown"`` if the ID is not in the dataset.
        """
        cat = self._categories.get(category_id)
        return cat["name"] if cat else "unknown"

    # ------------------------------------------------------------------
    # Iteration
    # ------------------------------------------------------------------

    def iter_images(self) -> Iterator[tuple[ImageMeta, list[Annotation]]]:
        """Yield ``(image_meta, annotations)`` for every image in the dataset."""
        for image_id in self.image_ids:
            yield self._images[image_id], self.get_annotations(image_id)

    def __len__(self) -> int:
        return len(self._images)

    def __repr__(self) -> str:
        return (
            f"CocoDataset(path={self._path!r}, "
            f"images={len(self._images)}, "
            f"categories={len(self._categories)})"
        )
