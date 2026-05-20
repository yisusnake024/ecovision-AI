"""Servicio de detección IA con modelo entrenado (.keras) o modo mock."""
import json
import logging
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np

logger = logging.getLogger(__name__)

_AI_MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "ai_models"
_LABELS_TRAINED_PATH = _AI_MODELS_DIR / "class_labels.json"
_LABELS_UI_PATH = _AI_MODELS_DIR / "labels.json"

# Metadatos UI por id de clase (recomendaciones, badges, etc.)
_DEFAULT_META = {
    "carton": {
        "badge": "bg-amber-700/30 text-amber-200 border-amber-600/40",
        "emoji": "🟤",
        "examples": "Cajas, periódicos, cartón",
        "disposal": "Contenedor azul. Evita cartón manchado con grasa.",
        "impact": "Cada tonelada reciclada salva ~17 árboles.",
    },
    "metal": {
        "badge": "bg-slate-500/20 text-slate-200 border-slate-400/40",
        "emoji": "⚪",
        "examples": "Latas de aluminio, chatarra",
        "disposal": "Contenedor amarillo o punto limpio para metales.",
        "impact": "Reciclar aluminio ahorra un 95% de energía.",
    },
    "organico": {
        "badge": "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
        "emoji": "🟢",
        "examples": "Restos de comida, hojas, madera",
        "disposal": "Composta o contenedor orgánico municipal.",
        "impact": "Reduce emisiones de metano en vertederos.",
    },
    "plastico": {
        "badge": "bg-blue-500/20 text-blue-300 border-blue-500/40",
        "emoji": "🔵",
        "examples": "Botellas PET, bolsas, envases",
        "disposal": "Enjuaga y deposita en contenedor amarillo/azul según tu municipio.",
        "impact": "Reciclar PET ahorra hasta un 88% de energía vs. producción nueva.",
    },
    "vidrio": {
        "badge": "bg-yellow-500/20 text-yellow-200 border-yellow-500/40",
        "emoji": "🟡",
        "examples": "Botellas, frascos",
        "disposal": "Contenedor verde de vidrio. Retira tapas metálicas.",
        "impact": "El vidrio es 100% reciclable infinitamente.",
    },
}


# Índices fijos según class_labels.json (carton, metal, organico, plastico, vidrio)
_PLASTICO_IDX = 3
_VIDRIO_IDX = 4


class AIService:
    def __init__(
        self,
        model_path: str,
        confidence_threshold: float = 0.75,
        use_tta: bool = False,
        resolve_glass_plastic: bool = True,
    ):
        self.model_path = Path(model_path)
        if not self.model_path.is_absolute():
            self.model_path = _AI_MODELS_DIR.parent / self.model_path
        self.confidence_threshold = confidence_threshold
        self.use_tta = use_tta
        self.resolve_glass_plastic = resolve_glass_plastic
        self._model = None
        self._load_error: Optional[str] = None
        self._labels: List[Dict] = self._load_labels()
        self._try_load_model()

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def is_mock(self) -> bool:
        return self._model is None or not self._labels

    def _load_ui_metadata(self) -> Dict[str, Dict]:
        meta = dict(_DEFAULT_META)
        if _LABELS_UI_PATH.exists():
            with open(_LABELS_UI_PATH, encoding="utf-8") as f:
                for cat in json.load(f).get("categories", []):
                    cid = cat.get("id")
                    if cid == "papel":
                        meta.setdefault("carton", {}).update(
                            {k: cat[k] for k in ("badge", "emoji", "examples", "disposal", "impact") if k in cat}
                        )
                    meta.setdefault(cid, {}).update(
                        {k: cat[k] for k in ("badge", "emoji", "examples", "disposal", "impact") if k in cat}
                    )
        return meta

    def _load_labels(self) -> List[Dict]:
        """Orden de índices del modelo entrenado + metadatos para la UI."""
        meta = self._load_ui_metadata()

        if _LABELS_TRAINED_PATH.exists():
            with open(_LABELS_TRAINED_PATH, encoding="utf-8") as f:
                data = json.load(f)
            categories = sorted(data.get("categories", []), key=lambda c: c.get("index", 0))
        elif _LABELS_UI_PATH.exists():
            with open(_LABELS_UI_PATH, encoding="utf-8") as f:
                categories = json.load(f).get("categories", [])
        else:
            categories = []

        labels = []
        for cat in categories:
            cid = cat.get("id", "")
            m = meta.get(cid, _DEFAULT_META.get(cid, {}))
            labels.append(
                {
                    "id": cid,
                    "name": cat.get("name", cid.capitalize()),
                    "badge": m.get("badge", ""),
                    "emoji": m.get("emoji", ""),
                    "examples": m.get("examples", ""),
                    "disposal": m.get("disposal", ""),
                    "impact": m.get("impact", ""),
                }
            )
        return labels

    def _labels_from_default(self) -> Dict:
        cid = random.choice(list(_DEFAULT_META.keys()))
        m = _DEFAULT_META[cid]
        return {"id": cid, "name": cid.capitalize(), **m}

    def _try_load_model(self):
        if not self.model_path.exists():
            self._load_error = f"Archivo no encontrado: {self.model_path}"
            logger.warning("Modelo IA no encontrado: %s", self.model_path)
            return
        try:
            import tensorflow as tf

            self._model = tf.keras.models.load_model(self.model_path)
            logger.info(
                "Modelo IA cargado: %s (%d clases)",
                self.model_path.name,
                len(self._labels),
            )
        except Exception as exc:
            self._model = None
            self._load_error = str(exc)
            logger.exception("No se pudo cargar el modelo IA: %s", self.model_path)

    def _infer_probs(self, image_array: np.ndarray) -> np.ndarray:
        batch = np.expand_dims(image_array, axis=0)
        return self._model.predict(batch, verbose=0)[0]

    def _resolve_glass_plastic_confusion(
        self, probs: np.ndarray
    ) -> tuple[np.ndarray, Optional[str]]:
        """
        El modelo suele confundir botellas de vidrio transparente con plástico PET.
        Si plástico y vidrio dominan y están muy cerca, favorece vidrio.
        """
        if not self.resolve_glass_plastic or len(probs) <= _VIDRIO_IDX:
            return probs, None

        p_plastic = float(probs[_PLASTICO_IDX])
        p_glass = float(probs[_VIDRIO_IDX])
        margin = abs(p_plastic - p_glass)

        top_two = np.argsort(probs)[::-1][:2]
        top_ids = {self._labels[int(i)]["id"] for i in top_two if int(i) < len(self._labels)}
        if top_ids != {"plastico", "vidrio"}:
            return probs, None

        # Plástico ganó por poco y vidrio tiene probabilidad relevante → botella transparente
        if (
            p_plastic > p_glass
            and margin < 0.40
            and p_glass >= 0.22
            and p_plastic < 0.72
        ):
            adjusted = probs.astype(np.float64).copy()
            adjusted[_VIDRIO_IDX] = max(p_glass, p_plastic) + 0.05
            adjusted[_PLASTICO_IDX] = min(p_plastic, 0.30)
            adjusted = adjusted / adjusted.sum()
            logger.info(
                "Ambigüedad vidrio/plástico resuelta → vidrio (plástico=%.2f, vidrio=%.2f)",
                p_plastic,
                p_glass,
            )
            return adjusted.astype(np.float32), "glass_plastic"

        return probs, None

    def predict_image(
        self,
        image_array: np.ndarray,
        use_tta: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Predicción desde tensor preprocesado (224×224, [0,1])."""
        return self.predict(image_array, use_tta=use_tta)

    def predict_from_path(self, image_path: Union[str, Path]) -> Dict[str, Any]:
        from app.services.image_preprocess import preprocess_image_path

        tensor = preprocess_image_path(Path(image_path))
        return self.predict(tensor)

    def predict(self, image_array: np.ndarray, use_tta: Optional[bool] = None) -> Dict[str, Any]:
        if use_tta is None:
            use_tta = self.use_tta

        resolver_note = None
        if self._model is not None and self._labels:
            probs = self._infer_probs(image_array)
            if use_tta:
                flipped = np.flip(image_array, axis=1).copy()
                probs = (probs + self._infer_probs(flipped)) / 2.0

            probs, resolver_note = self._resolve_glass_plastic_confusion(probs)

            idx = int(np.argmax(probs))
            confidence = float(probs[idx])
            category = self._labels[idx] if idx < len(self._labels) else self._labels[0]
            top_k = self._build_top_k(probs, top_n=3)
        else:
            category = random.choice(self._labels) if self._labels else self._labels_from_default()
            confidence = round(random.uniform(self.confidence_threshold, 0.98), 3)
            top_k = [{"name": category["name"], "confidence": confidence}]

        uncertain = confidence < self.confidence_threshold
        if resolver_note == "glass_plastic":
            uncertain = confidence < max(self.confidence_threshold, 0.55)

        return {
            "category_id": category["id"],
            "category_name": category["name"],
            "badge_class": category.get("badge", ""),
            "emoji": category.get("emoji", ""),
            "confidence": confidence,
            "examples": category.get("examples", ""),
            "recommendation": category.get("disposal", ""),
            "impact": category.get("impact", ""),
            "mock": self._model is None,
            "uncertain": uncertain,
            "top_k": top_k,
            "resolver_note": resolver_note,
        }

    def _build_top_k(self, probs: np.ndarray, top_n: int = 3) -> List[Dict]:
        indices = np.argsort(probs)[::-1][:top_n]
        out = []
        for i in indices:
            label = self._labels[int(i)]
            out.append(
                {
                    "id": label["id"],
                    "name": label["name"],
                    "confidence": float(probs[int(i)]),
                }
            )
        return out
