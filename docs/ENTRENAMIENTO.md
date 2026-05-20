# Módulo de entrenamiento IA — EcoVision AI

Guía del clasificador de residuos (5 clases) con **MobileNetV2** + **Transfer Learning**.

---

## Estructura del proyecto ML

```
ecovision-ai/
├── dataset/              # Datos (raw, train, val)
│   └── README.md
├── entrenamiento/        # Scripts de entrenamiento
│   ├── model_builder.py  # Arquitectura MobileNetV2
│   └── train.py          # Pipeline principal
├── model/                # Salidas (modelo, gráficas, JSON)
├── notebooks/            # Google Colab
├── utils/                # Config, preprocessing, plots, inferencia
└── docs/ENTRENAMIENTO.md
```

### Propósito de cada archivo

| Archivo | Propósito |
|---------|-----------|
| `utils/config.py` | Rutas, hiperparámetros, nombres de clases |
| `utils/preprocessing.py` | ImageDataGenerator, augmentation, split train/val |
| `utils/labels.py` | JSON de etiquetas para Flask |
| `utils/plotting.py` | Gráficas accuracy/loss |
| `utils/inference.py` | Predicción sin Flask (pruebas) |
| `entrenamiento/model_builder.py` | Modelo Keras (base congelada + Dense) |
| `entrenamiento/train.py` | Entrena, guarda, visualiza |

---

## Google Colab

1. Sube el proyecto a Drive o clónalo:
   ```python
   !git clone https://github.com/TU_USUARIO/ecovision-ai.git
   %cd ecovision-ai
   ```
2. Instala dependencias:
   ```python
   !pip install -q tensorflow opencv-python-headless matplotlib
   ```
3. Monta dataset en `dataset/raw/` (sube zip o desde Drive).
4. Entrena:
   ```python
   !python entrenamiento/train.py --epochs 20
   ```
5. Descarga `model/modelo_residuos.keras` y `model/class_labels.json`.

Abre también: `notebooks/entrenar_residuos_colab.ipynb`

---

## Integración futura con Flask

Cuando el modelo esté entrenado:

```powershell
copy model\modelo_residuos.keras ai_models\modelo_residuos.keras
copy model\class_labels.json ai_models\class_labels.json
```

En `.env`:
```env
MODEL_PATH=ai_models/modelo_residuos.keras
```

Usar `utils/inference.WasteClassifier` o conectar `ai_service.py` al `.keras`.

---

## Comandos útiles

```powershell
cd C:\Users\Jesus Cardona\ecovision-ai
.\venv\Scripts\Activate.ps1
pip install matplotlib  # si falta

python entrenamiento/train.py --split-only   # solo dividir dataset
python entrenamiento/train.py                # entrenar
python entrenamiento/train.py --fine-tune    # + ajuste fino
```

Probar inferencia:
```powershell
python -c "from utils.inference import WasteClassifier; c=WasteClassifier(); print(c.predict_from_path('dataset/val/plastico/ejemplo.jpg'))"
```
