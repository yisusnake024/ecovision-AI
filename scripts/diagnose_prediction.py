"""Diagnóstico rápido del pipeline de predicción."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.ai_service import AIService
from app.services.image_preprocess import preprocess_image_path
from utils.preprocessing import preprocess_image_array


def main():
    model_path = ROOT / "ai_models" / "modelo_residuos.keras"
    svc = AIService(str(model_path), 0.75)
    print("Model loaded:", svc._model is not None)
    print("Labels:", [l["id"] for l in svc._labels])
    print("Mock mode would be:", svc._model is None or not svc._labels)

    with open(ROOT / "ai_models" / "class_labels.json", encoding="utf-8") as f:
        cl = json.load(f)
    print("class_labels.json:", cl["class_names"])

    samples = []
    for base in [ROOT / "dataset" / "raw", ROOT / "dataset" / "val", ROOT / "app" / "static" / "uploads"]:
        if base.exists():
            samples.extend(list(base.rglob("*.jpg"))[:10])
            samples.extend(list(base.rglob("*.png"))[:10])
            samples.extend(list(base.rglob("*.jpeg"))[:5])

    if not samples:
        print("No sample images found under dataset/ or uploads/")
        return

    print(f"\nTesting {min(15, len(samples))} images...")
    correct = 0
    total = 0
    for p in samples[:15]:
        hint = p.parent.name.lower()
        pil_arr = preprocess_image_path(p)
        bgr = cv2.imread(str(p))
        cv_arr = None
        if bgr is not None:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            cv_arr = preprocess_image_array(rgb)
            diff = float(np.abs(pil_arr - cv_arr).max())
        else:
            diff = -1.0

        r_no_tta = svc.predict(pil_arr, use_tta=False)
        r_tta = svc.predict(pil_arr, use_tta=True)
        ok = hint in r_no_tta["category_id"] or hint == "papel" and r_no_tta["category_id"] == "carton"
        if hint in cl["class_names"]:
            total += 1
            if r_no_tta["category_id"] == hint:
                correct += 1

        print(f"\n{p.relative_to(ROOT)}")
        print(f"  expected folder: {hint}")
        print(f"  PIL vs OpenCV max diff: {diff}")
        print(f"  pred (no TTA): {r_no_tta['category_id']} conf={r_no_tta['confidence']:.3f} mock={r_no_tta['mock']}")
        print(f"  pred (TTA):    {r_tta['category_id']} conf={r_tta['confidence']:.3f}")
        if r_no_tta.get("top_k"):
            print("  top3:", [(t["id"], round(t["confidence"], 3)) for t in r_no_tta["top_k"]])

    if total:
        print(f"\nAccuracy vs folder name (rough): {correct}/{total} = {100*correct/total:.1f}%")


if __name__ == "__main__":
    main()
