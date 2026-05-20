import json
from pathlib import Path

import numpy as np

from app.services.ai_service import AIService


def test_ai_service_mock_predict():
    service = AIService("ai_models/missing.h5", 0.75)
    image = np.zeros((224, 224, 3), dtype=np.float32)
    result = service.predict(image)
    assert "category_name" in result
    assert 0 < result["confidence"] <= 1


def test_labels_file_exists():
    labels = Path("ai_models/labels.json")
    data = json.loads(labels.read_text(encoding="utf-8"))
    assert len(data["categories"]) == 6


def test_glass_plastic_resolver():
    import numpy as np

    service = AIService("ai_models/missing.h5", resolve_glass_plastic=True)
    probs = np.array([0.01, 0.10, 0.02, 0.58, 0.26], dtype=np.float32)
    adjusted, note = service._resolve_glass_plastic_confusion(probs)
    assert note == "glass_plastic"
    assert int(np.argmax(adjusted)) == 4
