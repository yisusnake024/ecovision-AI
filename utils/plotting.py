"""Visualización de métricas de entrenamiento."""
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt


def plot_training_history(history: Any, save_path: Path) -> Path:
    hist = history.history
    save_path.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    axes[0].plot(hist["accuracy"], label="Train accuracy")
    if "val_accuracy" in hist:
        axes[0].plot(hist["val_accuracy"], label="Val accuracy")
    axes[0].set_title("Accuracy")
    axes[0].set_xlabel("Época")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(hist["loss"], label="Train loss")
    if "val_loss" in hist:
        axes[1].plot(hist["val_loss"], label="Val loss")
    axes[1].set_title("Loss")
    axes[1].set_xlabel("Época")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    return save_path


def save_history_json(history: Any, path: Path) -> Path:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(history.history, indent=2), encoding="utf-8")
    return path
