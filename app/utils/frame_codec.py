"""Decodificación de frames enviados desde el navegador (base64 / data URL)."""
from __future__ import annotations

import base64
import re
from typing import Tuple

import cv2
import numpy as np

_DATA_URL_RE = re.compile(r"^data:image/(?P<fmt>\w+);base64,(?P<data>.+)$", re.DOTALL)


def decode_data_url_to_bgr(data_url: str, max_bytes: int = 2_000_000) -> np.ndarray:
    """
    Convierte un data URL JPEG/PNG del canvas a ndarray BGR (OpenCV).

    Raises:
        ValueError: formato inválido, payload vacío o demasiado grande.
    """
    if not data_url or not isinstance(data_url, str):
        raise ValueError("No se recibió imagen del frame.")

    raw = data_url.strip()
    match = _DATA_URL_RE.match(raw)
    if match:
        encoded = match.group("data").strip()
    elif "," in raw:
        encoded = raw.split(",", 1)[1].strip()
    else:
        encoded = raw

    try:
        binary = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise ValueError("Frame corrupto: no se pudo decodificar base64.") from exc

    if len(binary) > max_bytes:
        raise ValueError("Frame demasiado grande. Reduce calidad o resolución.")
    if len(binary) < 100:
        raise ValueError("Frame vacío o inválido.")

    arr = np.frombuffer(binary, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("No se pudo leer el frame (imagen corrupta).")

    return bgr


def encode_bgr_to_jpeg_bytes(bgr: np.ndarray, quality: int = 85) -> bytes:
    """Codifica BGR a JPEG para guardar en Storage."""
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise ValueError("No se pudo codificar la captura.")
    return buf.tobytes()
