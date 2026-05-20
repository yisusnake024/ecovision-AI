"""Guardado y carga de etiquetas de clases para Flask."""
import json
from pathlib import Path
from typing import Dict, List

from utils.config import CLASS_DISPLAY_NAMES, CLASS_NAMES, LABELS_PATH


def build_labels_payload(class_names: List[str] | None = None) -> Dict:
    names = class_names or CLASS_NAMES
    categories = []
    for i, name in enumerate(names):
        categories.append(
            {
                "id": name,
                "name": CLASS_DISPLAY_NAMES.get(name, name.capitalize()),
                "index": i,
            }
        )
    return {
        "model": "mobilenetv2_transfer_learning",
        "num_classes": len(names),
        "class_names": names,
        "class_indices": {name: i for i, name in enumerate(names)},
        "categories": categories,
    }


def save_labels(path: Path | None = None, class_names: List[str] | None = None) -> Path:
    path = path or LABELS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_labels_payload(class_names)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_labels(path: Path | None = None) -> Dict:
    path = path or LABELS_PATH
    with open(path, encoding="utf-8") as f:
        return json.load(f)
