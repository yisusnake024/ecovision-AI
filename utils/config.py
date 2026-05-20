"""
Configuración central del módulo de entrenamiento EcoVision AI.

Todos los scripts importan desde aquí para mantener rutas y hiperparámetros consistentes.
"""
from pathlib import Path

# Raíz del repositorio (ecovision-ai/)
ROOT_DIR = Path(__file__).resolve().parents[1]

# --- Rutas ---
DATASET_DIR = ROOT_DIR / "dataset"
DATASET_RAW_DIR = DATASET_DIR / "raw"
DATASET_TRAIN_DIR = DATASET_DIR / "train"
DATASET_VAL_DIR = DATASET_DIR / "val"

MODEL_OUTPUT_DIR = ROOT_DIR / "model"
ENTRENAMIENTO_DIR = ROOT_DIR / "entrenamiento"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"

# Archivos de salida (integración futura con Flask → copiar a ai_models/)
MODEL_FILENAME = "modelo_residuos.keras"
LABELS_FILENAME = "class_labels.json"
HISTORY_FILENAME = "training_history.json"
HISTORY_PLOT_FILENAME = "training_metrics.png"

MODEL_PATH = MODEL_OUTPUT_DIR / MODEL_FILENAME
LABELS_PATH = MODEL_OUTPUT_DIR / LABELS_FILENAME
HISTORY_PATH = MODEL_OUTPUT_DIR / HISTORY_FILENAME
HISTORY_PLOT_PATH = MODEL_OUTPUT_DIR / HISTORY_PLOT_FILENAME

# --- Clases (orden alfabético = orden de ImageDataGenerator.flow_from_directory) ---
CLASS_NAMES = ["carton", "metal", "organico", "plastico", "vidrio"]

CLASS_DISPLAY_NAMES = {
    "carton": "Cartón",
    "metal": "Metal",
    "organico": "Orgánico",
    "plastico": "Plástico",
    "vidrio": "Vidrio",
}

# --- Imagen ---
IMG_HEIGHT = 224
IMG_WIDTH = 224
IMG_SIZE = (IMG_HEIGHT, IMG_WIDTH)
CHANNELS = 3

# --- Entrenamiento (ajustar en Colab si hay GPU) ---
BATCH_SIZE = 32
EPOCHS = 25
LEARNING_RATE = 1e-4
VALIDATION_SPLIT = 0.2
SEED = 42

# Transfer learning: épocas extra tras descongelar (fine-tuning opcional)
FINE_TUNE_EPOCHS = 10
FINE_TUNE_LEARNING_RATE = 1e-5
UNFREEZE_FROM_LAYER = 100

# MobileNetV2
BASE_MODEL_NAME = "mobilenet_v2"
WEIGHTS = "imagenet"
DROPOUT_RATE = 0.3

# Recomendaciones de dataset (documentación)
MIN_IMAGES_PER_CLASS = 200
RECOMMENDED_IMAGES_PER_CLASS = 500
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
