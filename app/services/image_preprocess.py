"""
Preprocesamiento alineado con ImageDataGenerator de Keras (entrenamiento).

- EXIF (fotos de móvil) vía PIL
- Redimensionado BILINEAR 224×224 (igual que flow_from_directory en TF 2.x)
- Escala [0, 1] con /255
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

IMG_SIZE = (224, 224)
# TensorFlow/Keras ImageDataGenerator usa BILINEAR al redimensionar
_RESAMPLE = Image.Resampling.BILINEAR


def load_rgb_image(path: Path) -> Image.Image:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def preprocess_pil_image(img: Image.Image) -> np.ndarray:
    """Tensor listo para el modelo: (224, 224, 3) float32 en [0, 1]."""
    img = img.resize(IMG_SIZE, _RESAMPLE)
    return np.asarray(img, dtype=np.float32) / 255.0


def preprocess_image_path(path: Path) -> np.ndarray:
    return preprocess_pil_image(load_rgb_image(path))
