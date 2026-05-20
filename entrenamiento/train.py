"""
Script principal de entrenamiento — EcoVision AI.

Uso local o Google Colab (desde la raíz del proyecto):

    python entrenamiento/train.py
    python entrenamiento/train.py --split-only
    python entrenamiento/train.py --fine-tune

En Colab:
    %cd /content/ecovision-ai
    !python entrenamiento/train.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Asegura imports desde la raíz del proyecto
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tensorflow as tf
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau

from entrenamiento.model_builder import build_model, unfreeze_for_fine_tuning
from utils.config import (
    BATCH_SIZE,
    DATASET_TRAIN_DIR,
    DATASET_VAL_DIR,
    EPOCHS,
    FINE_TUNE_EPOCHS,
    FINE_TUNE_LEARNING_RATE,
    HISTORY_PATH,
    HISTORY_PLOT_PATH,
    LEARNING_RATE,
    MODEL_PATH,
)
from utils.labels import save_labels
from utils.plotting import plot_training_history, save_history_json
from utils.preprocessing import create_data_generators, split_raw_dataset


def parse_args():
    p = argparse.ArgumentParser(description="Entrenar clasificador de residuos EcoVision AI")
    p.add_argument("--split-only", action="store_true", help="Solo dividir raw → train/val")
    p.add_argument("--fine-tune", action="store_true", help="Segunda fase: descongelar capas")
    p.add_argument("--epochs", type=int, default=EPOCHS)
    p.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    return p.parse_args()


def get_callbacks() -> list:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    return [
        EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True, verbose=1),
        ModelCheckpoint(
            filepath=str(MODEL_PATH),
            monitor="val_accuracy",
            save_best_only=True,
            mode="max",
            verbose=1,
        ),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=3, min_lr=1e-7, verbose=1),
    ]


def main():
    args = parse_args()

    print("=" * 60)
    print("EcoVision AI — Entrenamiento MobileNetV2")
    print("=" * 60)
    print(f"TensorFlow: {tf.__version__}")
    gpus = tf.config.list_physical_devices("GPU")
    print(f"GPUs: {gpus if gpus else 'CPU'}")

    if not DATASET_TRAIN_DIR.exists() or not list(DATASET_TRAIN_DIR.glob("*/*")):
        print("\n[1/4] Dividiendo dataset/raw → train/val ...")
        n_train, n_val = split_raw_dataset()
        print(f"      Train: {n_train} | Val: {n_val}")
    else:
        print("\n[1/4] Usando train/val existentes (usa --split-only para regenerar)")

    if args.split_only:
        print("Split completado. Salida.")
        return

    print("\n[2/4] Cargando generadores con augmentation ...")
    train_gen, val_gen, class_indices = create_data_generators(batch_size=args.batch_size)
    print(f"      class_indices: {class_indices}")

    print("\n[3/4] Entrenando (base congelada) ...")
    model = build_model(learning_rate=LEARNING_RATE)
    model.summary()

    history = model.fit(
        train_gen,
        epochs=args.epochs,
        validation_data=val_gen,
        callbacks=get_callbacks(),
        verbose=1,
    )

    if args.fine_tune:
        print("\n[3b] Fine-tuning (capas finales descongeladas) ...")
        model = unfreeze_for_fine_tuning(model)
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=FINE_TUNE_LEARNING_RATE),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )
        history_ft = model.fit(
            train_gen,
            epochs=FINE_TUNE_EPOCHS,
            validation_data=val_gen,
            callbacks=get_callbacks(),
            verbose=1,
        )
        for k, v in history_ft.history.items():
            history.history.setdefault(k, []).extend(v)

    print("\n[4/4] Guardando artefactos ...")
    model.save(MODEL_PATH)
    save_labels(class_names=sorted(class_indices.keys(), key=lambda x: class_indices[x]))
    save_history_json(history, HISTORY_PATH)
    plot_training_history(history, HISTORY_PLOT_PATH)

    print(f"\nModelo:    {MODEL_PATH}")
    print(f"Etiquetas: {MODEL_PATH.parent / 'class_labels.json'}")
    print(f"Gráficas:  {HISTORY_PLOT_PATH}")
    print("\nIntegración Flask (cuando estés listo):")
    print("  copy model\\modelo_residuos.keras ai_models\\")
    print("  copy model\\class_labels.json ai_models\\labels_train.json")


if __name__ == "__main__":
    main()
