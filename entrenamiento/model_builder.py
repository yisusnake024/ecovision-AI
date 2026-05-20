"""
Construcción del modelo: Transfer Learning con MobileNetV2.

Fase 1: base congelada + cabeza Dense.
Fase 2 (opcional): descongelar capas finales para fine-tuning.
"""
from __future__ import annotations

import tensorflow as tf
from tensorflow.keras import Model, layers
from tensorflow.keras.applications import MobileNetV2

from utils.config import (
    CLASS_NAMES,
    DROPOUT_RATE,
    IMG_SIZE,
    LEARNING_RATE,
    UNFREEZE_FROM_LAYER,
    WEIGHTS,
)


def build_model(num_classes: int | None = None, learning_rate: float = LEARNING_RATE) -> Model:
    """
    MobileNetV2 (ImageNet) + GlobalAveragePooling + Dropout + Dense softmax.

    La base se congela inicialmente para entrenar solo la cabeza clasificadora.
    """
    num_classes = num_classes or len(CLASS_NAMES)

    base = MobileNetV2(
        input_shape=(*IMG_SIZE, 3),
        include_top=False,
        weights=WEIGHTS,
    )
    base.trainable = False

    inputs = layers.Input(shape=(*IMG_SIZE, 3))
    x = base(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(DROPOUT_RATE)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    model = Model(inputs, outputs, name="ecovision_mobilenetv2")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def unfreeze_for_fine_tuning(model: Model, from_layer: int = UNFREEZE_FROM_LAYER) -> Model:
    """Descongela capas finales de MobileNetV2 para ajuste fino."""
    base = None
    for layer in model.layers:
        if isinstance(layer, Model) and "mobilenet" in layer.name.lower():
            base = layer
            break
    if base is None:
        for layer in model.layers[1:]:
            if hasattr(layer, "layers"):
                base = layer
                break

    if base is not None:
        base.trainable = True
        for layer in base.layers[:from_layer]:
            layer.trainable = False

    return model
