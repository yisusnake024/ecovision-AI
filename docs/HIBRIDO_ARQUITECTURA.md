# Arquitectura híbrida YOLO + Keras — EcoVision AI

## Resumen

EcoVision AI extiende el sistema existente (Flask + `modelo_residuos.keras` + Supabase) con un **pipeline híbrido** bajo la ruta `/hybrid`, sin modificar `/detect` ni `/realtime`.

| Capa | Responsabilidad |
|------|-----------------|
| **YOLOv8** | Localizar objetos en el frame (bounding boxes) |
| **OpenCV** | Recortar cada detección |
| **Keras** | Clasificar/refinar categoría de residuo (5 clases) |
| **Flask** | Orquestar APIs y UI |
| **Supabase** | Historial e imágenes |

## Flujo completo

```
Cámara / imagen
      ↓
OpenCV (frame BGR o decode base64)
      ↓
YOLOv8 → lista de bbox + confianza + etiqueta COCO
      ↓
Por cada bbox:
  OpenCV crop (+ padding 5 %)
      ↓
  Preprocess 224×224 RGB [0,1]
      ↓
  modelo_residuos.keras → plástico, cartón, vidrio, metal, orgánico
      ↓
  Confianza combinada = YOLO_conf × Keras_conf  (modo multiply)
      ↓
Flask JSON → frontend (canvas overlay + panel)
      ↓
Supabase (mejor detección, throttle, origen [Híbrido])
```

### Fallback

Si YOLO no está instalado, no detecta objetos o `use_yolo=false` (optimización cada N frames):

- Se clasifica el **frame completo** con Keras (igual que `/realtime`).
- Modo API: `keras_fallback` o `keras_only`.

## Estructura de módulos

```
app/
  ia/
    cv/           # crops, geometría bbox
    yolo/         # YOLODetector (Ultralytics)
    keras/        # KerasClassifier (envuelve AIService)
    hybrid/       # HybridPipeline
    preprocess.py # tensor 224×224 (tiempo real)
  services/
    ai_service.py       # EXISTENTE — carga .keras
    realtime_service.py # EXISTENTE — solo Keras
    hybrid_service.py   # NUEVO — orquestación híbrida
  routes/
    detection.py  # EXISTENTE
    realtime.py   # EXISTENTE
    hybrid.py     # NUEVO /hybrid/*
  static/js/
    realtime_camera.js  # EXISTENTE
    hybrid_camera.js    # NUEVO — bounding boxes
  templates/hybrid/
    monitor.html
    upload.html
    results.html
```

## Rutas

| Ruta | Descripción |
|------|-------------|
| `GET /hybrid/` | Monitor en vivo con overlay |
| `GET /hybrid/upload` | Subida imagen multi-objeto |
| `POST /hybrid/api/predict` | Frame JSON → detecciones |
| `GET /hybrid/api/status` | Estado YOLO/Keras |
| `POST /hybrid/analyze` | Formulario subida |

## Variables de entorno

Ver `.env.example`: `YOLO_*`, `HYBRID_*`, `REALTIME_*`.

## Optimización de rendimiento

1. **Singletons** en `create_app()`: `AIService`, `YOLODetector`, `HybridPipeline`.
2. **`HYBRID_YOLO_EVERY_N_FRAMES=2`**: frames intermedios solo Keras (más rápidos).
3. **`YOLO_IMG_SIZE=320`**: inferencia YOLO más ligera que 640.
4. **`inFlight` en JS**: no solapar peticiones HTTP.
5. **`REALTIME_PREDICT_INTERVAL_MS` / `HYBRID_PREDICT_INTERVAL_MS`**: limitar FPS de análisis.
6. **Render/cloud**: usar `gunicorn` 1 worker si la RAM es limitada; considerar `YOLO_DEVICE=cpu` y modelo `yolov8n.pt`.

## Modelo YOLO personalizado

Coloca un `.pt` entrenado en residuos en `ai_models/` y define:

```env
YOLO_MODEL_PATH=ai_models/residuos_yolov8.pt
```

Sin modelo custom, se usa `yolov8n.pt` (COCO): detecta objetos genéricos y Keras refina el tipo de residuo.

## Despliegue futuro

- Cámaras IP: sustituir `getUserMedia` por stream RTSP en backend.
- Múltiples modelos: registrar en `app.extensions` con factory.
- APIs externas: nuevo módulo `app/integrations/` sin tocar rutas actuales.
