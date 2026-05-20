"""
Inferencia standalone — reutilizable en Flask (futuro: ai_service.py).

    from utils.inference import WasteClassifier
    clf = WasteClassifier()
    print(clf.predict_from_path("test.jpg"))
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from utils.config import LABELS_PATH, MODEL_PATH
from utils.labels import load_labels
from utils.preprocessing import preprocess_image_array


class WasteClassifier:
    def __init__(self, model_path: Path | None = None, labels_path: Path | None = None):
        self.model_path = Path(model_path or MODEL_PATH)
        self.labels_path = Path(labels_path or LABELS_PATH)
        self._model = None
        self._class_names: List[str] = []

    def load(self) -> None:
        import tensorflow as tf

        if not self.model_path.exists():
            raise FileNotFoundError(f"Modelo no encontrado: {self.model_path}")
        self._model = tf.keras.models.load_model(self.model_path)
        self._class_names = load_labels(self.labels_path)["class_names"]

    def predict(self, image_rgb: np.ndarray) -> Dict[str, Any]:
        if self._model is None:
            self.load()
        batch = np.expand_dims(preprocess_image_array(image_rgb), axis=0)
        probs = self._model.predict(batch, verbose=0)[0]
        idx = int(np.argmax(probs))
        class_id = self._class_names[idx]
        labels_data = load_labels(self.labels_path)
        cat = next((c for c in labels_data["categories"] if c["id"] == class_id), None)
        return {
            "category_id": class_id,
            "category_name": cat["name"] if cat else class_id.capitalize(),
            "confidence": float(probs[idx]),
            "probabilities": {self._class_names[i]: float(probs[i]) for i in range(len(probs))},
        }

    def predict_from_path(self, image_path: str | Path) -> Dict[str, Any]:
        import cv2

        bgr = cv2.imread(str(image_path))
        if bgr is None:
            raise ValueError(f"No se pudo leer: {image_path}")
        return self.predict(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
