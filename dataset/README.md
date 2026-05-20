# Dataset — EcoVision AI

## Estructura de carpetas

Coloca **todas** tus imágenes originales aquí:

```
dataset/
├── raw/                    ← TUS FOTOS (una carpeta por clase)
│   ├── carton/
│   ├── metal/
│   ├── organico/
│   ├── plastico/
│   └── vidrio/
├── train/                  ← Generado automáticamente (80%)
└── val/                    ← Generado automáticamente (20%)
```

**Importante:** los nombres de carpeta deben ser **exactamente** en minúsculas:  
`carton`, `metal`, `organico`, `plastico`, `vidrio`.

El script `entrenamiento/train.py` copia de `raw/` a `train/` y `val/`.

---

## Cantidad recomendada de imágenes

| Nivel | Imágenes por clase | Total (5 clases) |
|-------|-------------------|------------------|
| Mínimo viable | 200 | ~1 000 |
| Recomendado | 500 | ~2 500 |
| Buen rendimiento | 800–1 000+ | ~4 000+ |

Más variedad (ángulos, fondos, iluminación) importa más que solo cantidad.

---

## Resolución y formato

| Parámetro | Recomendación |
|-----------|---------------|
| Resolución mínima | 224×224 px (el modelo redimensiona a 224×224) |
| Ideal al capturar | 640×640 o 800×600 |
| Formatos | `.jpg`, `.jpeg`, `.png`, `.webp` |
| Canales | RGB (a color) |

Evita imágenes muy borrosas o con varias categorías mezcladas en una sola foto.

---

## Datasets públicos gratuitos

Puedes combinar o adaptar estos (revisa licencia y renombra carpetas):

| Dataset | Contenido | Enlace |
|---------|-----------|--------|
| **TrashNet** | 6 clases de residuos | https://github.com/garythung/trashnet |
| **Garbage Classification** (Kaggle) | Plástico, vidrio, metal, etc. | https://www.kaggle.com/datasets/asdasdasasdas/garbage-classification |
| **Waste Classification** | Residuos domésticos | https://www.kaggle.com/search?q=waste+classification |
| **TACO** | Basura en entorno real | http://tacodataset.org/ |
| **Recycle Classification** | Material reciclable | Buscar en Kaggle "recycle classification" |

### Mapeo sugerido hacia nuestras 5 clases

| Tu carpeta | Origen típico en datasets |
|------------|---------------------------|
| `plastico` | plastic, PET, bottle |
| `carton` | cardboard, paper |
| `vidrio` | glass |
| `metal` | metal, can, aluminum |
| `organico` | organic, food, compost |

---

## Flujo de trabajo

```powershell
# 1. Descarga imágenes en dataset/raw/<clase>/
# 2. Entrena (divide + augmentation + MobileNetV2)
python entrenamiento/train.py
```

Ver guía completa: `docs/ENTRENAMIENTO.md`
