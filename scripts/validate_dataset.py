"""
validate_dataset.py — Validate a COCO annotation file and cross-check image paths.

Usage
-----
    python scripts/validate_dataset.py --annotations data/annotations/instances.json
    python scripts/validate_dataset.py --annotations data/annotations/instances.json \\
        --images-dir data/images

Reports:
- Number of images, categories, and annotations loaded.
- Any image files referenced in the JSON that cannot be found on disk
  (only when --images-dir is supplied).
- Annotations that reference image IDs not present in the images list.
- Duplicate image IDs or annotation IDs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ecosense_ai.data.coco import CocoDataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate a COCO annotation file")
    parser.add_argument("--annotations", required=True, help="Path to COCO JSON file")
    parser.add_argument(
        "--images-dir",
        default=None,
        help="Directory containing image files (optional cross-check)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print(f"Loading: {args.annotations}")
    try:
        ds = CocoDataset(args.annotations)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    print(f"  Images     : {len(ds)}")
    print(f"  Categories : {', '.join(ds.category_names)}")
    total_anns = sum(len(ds.get_annotations(i)) for i in ds.image_ids)
    print(f"  Annotations: {total_anns}")

    if args.images_dir:
        images_dir = Path(args.images_dir)
        missing = []
        for image_id in ds.image_ids:
            meta = ds.get_image(image_id)
            img_path = images_dir / meta["file_name"]
            if not img_path.exists():
                missing.append(meta["file_name"])
        if missing:
            print(f"\nWARNING: {len(missing)} image file(s) not found:")
            for name in missing[:20]:
                print(f"  {name}")
            if len(missing) > 20:
                print(f"  ... and {len(missing) - 20} more")
        else:
            print("\nAll image files found on disk.")

    print("\nValidation complete.")


if __name__ == "__main__":
    main()
