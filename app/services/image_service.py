"""Procesamiento de imágenes con OpenCV."""
import os
from pathlib import Path
from typing import Optional
from uuid import uuid4

import numpy as np
from PIL import UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.services.image_preprocess import preprocess_image_path


class ImageService:
    def __init__(self, upload_folder: str, allowed_extensions: set):
        self.upload_folder = Path(upload_folder)
        self.allowed_extensions = allowed_extensions
        self.upload_folder.mkdir(parents=True, exist_ok=True)

    def allowed_file(self, filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in self.allowed_extensions

    def save_upload(self, file: FileStorage) -> str:
        if not file or not file.filename:
            raise ValueError("No se recibió ningún archivo.")
        if not self.allowed_file(file.filename):
            raise ValueError("Formato no permitido. Usa PNG, JPG, JPEG o WEBP.")

        ext = secure_filename(file.filename).rsplit(".", 1)[-1].lower()
        filename = f"{uuid4().hex}.{ext}"
        path = self.upload_folder / filename
        file.save(path)
        return filename

    def preprocess(self, filename: str) -> np.ndarray:
        path = self.upload_folder / filename
        if not path.exists():
            raise FileNotFoundError(f"Imagen no encontrada: {filename}")
        try:
            return preprocess_image_path(path)
        except UnidentifiedImageError as exc:
            raise ValueError("La imagen está dañada o no es un formato válido.") from exc

    def get_public_url(self, filename: str) -> str:
        return f"/static/uploads/{filename}"
