"""Subida de imágenes a Supabase Storage o disco local."""
from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import TYPE_CHECKING, Tuple
from uuid import uuid4

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

if TYPE_CHECKING:
    from app.integrations.supabase.client import SupabaseClients


class StorageService:
    def __init__(
        self,
        upload_folder: str,
        allowed_extensions: set,
        clients: "SupabaseClients | None" = None,
        bucket: str = "waste-images",
        use_supabase: bool = False,
    ):
        self.upload_folder = Path(upload_folder)
        self.allowed_extensions = allowed_extensions
        self.clients = clients
        self.bucket = bucket
        self.use_supabase = bool(
            use_supabase and clients and clients.is_configured and clients.has_service_role
        )
        self.upload_folder.mkdir(parents=True, exist_ok=True)

    def allowed_file(self, filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in self.allowed_extensions

    def save_local(self, file: FileStorage) -> Tuple[str, Path]:
        """Guarda en disco local y devuelve (nombre, ruta absoluta)."""
        if not file or not file.filename:
            raise ValueError("No se recibió ningún archivo.")
        if not self.allowed_file(file.filename):
            raise ValueError("Formato no permitido. Usa PNG, JPG, JPEG o WEBP.")

        ext = secure_filename(file.filename).rsplit(".", 1)[-1].lower()
        filename = f"{uuid4().hex}.{ext}"
        path = self.upload_folder / filename
        file.save(path)
        return filename, path

    def upload_local_to_supabase(self, local_path: Path, user_id: str, filename: str) -> Tuple[str, str]:
        """Sube un archivo ya guardado en disco a Supabase Storage."""
        storage_path = f"{user_id}/{filename}"
        content = local_path.read_bytes()
        ext = filename.rsplit(".", 1)[-1].lower()
        content_type = mimetypes.guess_type(filename)[0] or f"image/{ext}"
        bucket = self.clients.admin().storage.from_(self.bucket)
        bucket.upload(
            path=storage_path,
            file=content,
            file_options={"content-type": content_type, "upsert": "false"},
        )
        public_url = bucket.get_public_url(storage_path)
        return public_url, storage_path

    def save(self, file: FileStorage, user_id: str) -> Tuple[str, str, str | None]:
        """
        Guarda siempre en local primero (para preprocesamiento fiable) y opcionalmente en Supabase.

        Returns:
            (local_filename, imagen_ref, storage_path)
            - local_filename: nombre en app/static/uploads (para preprocesar)
            - imagen_ref: URL pública o nombre local (para la BD)
        """
        filename, local_path = self.save_local(file)

        if self.use_supabase:
            public_url, storage_path = self.upload_local_to_supabase(local_path, user_id, filename)
            return filename, public_url, storage_path

        return filename, filename, None

    def resolve_url(self, imagen: str) -> str:
        if imagen.startswith("http://") or imagen.startswith("https://"):
            return imagen
        return f"/static/uploads/{imagen}" if not imagen.startswith("/") else imagen
