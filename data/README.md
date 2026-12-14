# EcoSense AI — data/

Place evaluation images and annotation files here.

## Expected layout

```
data/
├── images/          # Raw chamber images for evaluation
│   ├── plastic/
│   ├── metals/
│   ├── biodegradable/
│   └── mixed/
├── annotations/     # COCO-format JSON annotation files
│   └── instances.json
└── README.md
```

## COCO annotation format

Annotation files must follow the COCO JSON format:

```json
{
  "images":      [...],
  "categories":  [...],
  "annotations": [...]
}
```

Use the `validate_dataset.py` script to verify annotation files before running
evaluation.
