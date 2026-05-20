# EcoVision AI

Aplicación web de clasificación inteligente de residuos con Flask, OpenCV, TensorFlow y Tailwind CSS.

## Versiones compatibles

| Python | TensorFlow | NumPy | OpenCV | Notas |
|--------|------------|-------|--------|-------|
| **3.11** (recomendado) | 2.15.1 | 1.26.4 | 4.9.0.80 | Alineado con el plan del proyecto |
| **3.12 / 3.13** | 2.21.0 | 2.4.6 | 4.13.0.92 | Wheels precompilados; sin compilador C |

`requirements.txt` elige el stack automáticamente según tu versión de Python (marcadores PEP 508).

Si quieres **solo** el stack del plan en Python 3.11, usa `requirements-py311.txt`.

## Requisitos

- Python **3.11** (ideal) o 3.12 / 3.13
- Node.js 18+ (Tailwind CSS)

## Instalación

### Opción rápida (Windows)

```powershell
cd ecovision-ai
.\setup.ps1
```

### Manual

```powershell
cd ecovision-ai

# Recomendado: Python 3.11
py -3.11 -m venv venv

.\venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
pip install -r requirements-dev.txt   # opcional: tests

copy .env.example .env
npm install
npm run build:css
```

## Ejecutar

```powershell
flask run --debug
```

Abre http://127.0.0.1:5000

## TensorFlow y modelo IA

- Sin archivo `ai_models/waste_classifier_v1.h5` → clasificación en **modo demo** (mock).
- Con el modelo entrenado → carga automática vía `AIService`.

## Supabase

Guía paso a paso: [docs/SUPABASE.md](docs/SUPABASE.md)

```powershell
npm install
npx supabase login
npx supabase link --project-ref szsbyzwtrdmwvokiviev
npx supabase db push
python scripts/verify_supabase.py
```

## Entrenamiento del modelo IA

Guía completa: [docs/ENTRENAMIENTO.md](docs/ENTRENAMIENTO.md) · Colab: `notebooks/entrenar_residuos_colab.ipynb`

```powershell
pip install -r entrenamiento/requirements-train.txt
# Imágenes en dataset/raw/<clase>/
python entrenamiento/train.py
```

Salida: `model/modelo_residuos.keras`, `model/class_labels.json`, `model/training_metrics.png`

## Tests

```powershell
pytest tests -q
```
