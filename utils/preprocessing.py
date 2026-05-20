"""
Preprocesamiento: generadores Keras, augmentation y división train/val.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Tuple

import numpy as np
from tensorflow.keras.preprocessing.image import ImageDataGenerator

from utils.config import (
    BATCH_SIZE,
    CLASS_NAMES,
    DATASET_RAW_DIR,
    DATASET_TRAIN_DIR,
    DATASET_VAL_DIR,
    IMG_SIZE,
    SEED,
    SUPPORTED_EXTENSIONS,
    VALIDATION_SPLIT,
)


def _make_generators(rotation_range: int = 25) -> Tuple[ImageDataGenerator, ImageDataGenerator]:
    train_datagen = ImageDataGenerator(
        rescale=1.0 / 255.0,
        rotation_range=rotation_range,
        width_shift_range=0.15,
        height_shift_range=0.15,
        shear_range=0.12,
        zoom_range=0.15,
        horizontal_flip=True,
        brightness_range=(0.85, 1.15),
        fill_mode="nearest",
    )
    val_datagen = ImageDataGenerator(rescale=1.0 / 255.0)
    return train_datagen, val_datagen


def split_raw_dataset(
    raw_dir: Path | None = None,
    train_dir: Path | None = None,
    val_dir: Path | None = None,
    validation_split: float = VALIDATION_SPLIT,
    seed: int = SEED,
) -> Tuple[int, int]:
    """Copia dataset/raw/<clase>/ → train/ y val/."""
    raw_dir = raw_dir or DATASET_RAW_DIR
    train_dir = train_dir or DATASET_TRAIN_DIR
    val_dir = val_dir or DATASET_VAL_DIR

    if not raw_dir.exists():
        raise FileNotFoundError(
            f"No existe {raw_dir}. Crea subcarpetas: {', '.join(CLASS_NAMES)}"
        )

    rng = np.random.default_rng(seed)
    total_train = total_val = 0

    for class_name in CLASS_NAMES:
        src = raw_dir / class_name
        if not src.is_dir():
            raise FileNotFoundError(f"Falta carpeta de clase: {src}")

        images = [f for f in src.iterdir() if f.suffix.lower() in SUPPORTED_EXTENSIONS]
        if not images:
            raise ValueError(f"Sin imágenes en {src}")

        rng.shuffle(images)
        n_val = max(1, int(len(images) * validation_split))
        val_files, train_files = images[:n_val], images[n_val:]

        (train_dir / class_name).mkdir(parents=True, exist_ok=True)
        (val_dir / class_name).mkdir(parents=True, exist_ok=True)

        for f in train_files:
            shutil.copy2(f, train_dir / class_name / f.name)
            total_train += 1
        for f in val_files:
            shutil.copy2(f, val_dir / class_name / f.name)
            total_val += 1

    return total_train, total_val


def create_data_generators(
    train_dir: Path | None = None,
    val_dir: Path | None = None,
    batch_size: int = BATCH_SIZE,
) -> Tuple:
    train_dir = train_dir or DATASET_TRAIN_DIR
    val_dir = val_dir or DATASET_VAL_DIR
    train_gen, val_gen = _make_generators()

    train_flow = train_gen.flow_from_directory(
        str(train_dir),
        target_size=IMG_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        classes=CLASS_NAMES,
        shuffle=True,
        seed=SEED,
    )
    val_flow = val_gen.flow_from_directory(
        str(val_dir),
        target_size=IMG_SIZE,
        batch_size=batch_size,
        class_mode="categorical",
        classes=CLASS_NAMES,
        shuffle=False,
    )
    return train_flow, val_flow, train_flow.class_indices


def preprocess_image_array(image_rgb: np.ndarray) -> np.ndarray:
    """Misma normalización que en inferencia Flask (224×224, [0,1])."""
    import cv2

    resized = cv2.resize(image_rgb, IMG_SIZE, interpolation=cv2.INTER_LINEAR)
    return resized.astype(np.float32) / 255.0
