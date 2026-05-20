"""Servicio unificado: Auth, perfiles, clasificaciones y Storage."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from flask import session

from app.integrations.supabase.client import SupabaseClients
from app.models.classification import Classification
from app.models.user import User

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "instance"
_USERS_FILE = _DATA_DIR / "local_users.json"
_CLASS_FILE = _DATA_DIR / "local_classifications.json"

SESSION_ACCESS = "sb_access_token"
SESSION_REFRESH = "sb_refresh_token"


class SupabaseService:
    def __init__(self, clients: SupabaseClients, allow_local_fallback: bool = True):
        self.clients = clients
        self._enabled = clients.is_configured
        self._allow_local = allow_local_fallback
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._ensure_local_files()

    @property
    def enabled(self) -> bool:
        return self._enabled

    def _ensure_local_files(self):
        if not _USERS_FILE.exists():
            _USERS_FILE.write_text("{}", encoding="utf-8")
        if not _CLASS_FILE.exists():
            _CLASS_FILE.write_text("[]", encoding="utf-8")

    def _data_client(self):
        """Cliente con JWT del usuario (RLS) o admin si hay service role."""
        if not self._enabled:
            return None
        access = session.get(SESSION_ACCESS)
        refresh = session.get(SESSION_REFRESH, "")
        if access:
            return self.clients.for_session(access, refresh)
        if self.clients.has_service_role:
            return self.clients.admin()
        return self.clients.anon()

    def _auth_client(self):
        return self.clients.anon() if self._enabled else None

    @staticmethod
    def persist_session(auth_response) -> None:
        """Guarda tokens tras login/registro (preparado para OAuth futuro)."""
        sess = getattr(auth_response, "session", None)
        if sess and getattr(sess, "access_token", None):
            session[SESSION_ACCESS] = sess.access_token
            session[SESSION_REFRESH] = getattr(sess, "refresh_token", "") or ""

    @staticmethod
    def clear_session() -> None:
        session.pop(SESSION_ACCESS, None)
        session.pop(SESSION_REFRESH, None)

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def _load_users(self) -> Dict:
        return json.loads(_USERS_FILE.read_text(encoding="utf-8"))

    def _save_users(self, data: Dict):
        _USERS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_classifications(self) -> List[Dict]:
        return json.loads(_CLASS_FILE.read_text(encoding="utf-8"))

    def _save_classifications(self, data: List[Dict]):
        _CLASS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def register(self, email: str, password: str, nombre: str = "") -> User:
        email = email.strip().lower()
        client = self._auth_client()
        if client:
            resp = client.auth.sign_up(
                {
                    "email": email,
                    "password": password,
                    "options": {"data": {"nombre": nombre or email.split("@")[0]}},
                }
            )
            self.persist_session(resp)
            user_data = resp.user
            if user_data:
                return User(
                    id=str(user_data.id),
                    email=email,
                    nombre=nombre or email.split("@")[0],
                )
            raise ValueError("Registro incompleto. Revisa la confirmación de email en Supabase.")

        if not self._allow_local:
            raise ValueError("Supabase no disponible.")
        users = self._load_users()
        if email in users:
            raise ValueError("El correo ya está registrado.")
        user_id = str(uuid.uuid4())
        users[email] = {
            "id": user_id,
            "email": email,
            "nombre": nombre or email.split("@")[0],
            "password_hash": self._hash_password(password),
            "fecha_registro": datetime.utcnow().isoformat(),
        }
        self._save_users(users)
        return User(id=user_id, email=email, nombre=users[email]["nombre"])

    def login(self, email: str, password: str) -> Optional[User]:
        email = email.strip().lower()
        client = self._auth_client()
        if client:
            resp = client.auth.sign_in_with_password({"email": email, "password": password})
            self.persist_session(resp)
            u = resp.user
            meta = getattr(u, "user_metadata", None) or {}
            return User(
                id=str(u.id),
                email=email,
                nombre=meta.get("nombre", email.split("@")[0]),
            )

        if not self._allow_local:
            return None
        users = self._load_users()
        record = users.get(email)
        if not record or record["password_hash"] != self._hash_password(password):
            return None
        return User(id=record["id"], email=email, nombre=record["nombre"])

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        if self._enabled:
            try:
                db = self._data_client()
                if db:
                    row = (
                        db.table("profiles")
                        .select("id, email, nombre")
                        .eq("id", user_id)
                        .limit(1)
                        .execute()
                    )
                    if row.data:
                        p = row.data[0]
                        return User(id=str(p["id"]), email=p["email"], nombre=p.get("nombre", ""))
            except Exception:
                pass

        users = self._load_users()
        for record in users.values():
            if record["id"] == user_id:
                return User(id=record["id"], email=record["email"], nombre=record["nombre"])
        return None

    def save_classification(
        self,
        classification: Classification,
        storage_path: str | None = None,
    ) -> Classification:
        if not classification.id:
            classification.id = str(uuid.uuid4())

        row = {
            "id": classification.id,
            "user_id": classification.user_id,
            "imagen": classification.imagen,
            "storage_path": storage_path,
            "categoria": classification.categoria,
            "confianza": float(classification.confianza),
            "recomendacion": classification.recomendacion,
            "impacto": classification.impacto,
        }

        if self._enabled:
            try:
                self._data_client().table("classifications").insert(row).execute()
                return classification
            except Exception as exc:
                if not self._allow_local:
                    raise RuntimeError(f"No se pudo guardar en Supabase: {exc}") from exc

        payload = classification.to_dict()
        payload["storage_path"] = storage_path
        payload["fecha"] = datetime.utcnow().isoformat()
        data = self._load_classifications()
        data.insert(0, payload)
        self._save_classifications(data[:100])
        return classification

    def get_classifications(self, user_id: str, limit: int = 10) -> List[Classification]:
        if self._enabled:
            try:
                resp = (
                    self._data_client()
                    .table("classifications")
                    .select("*")
                    .eq("user_id", user_id)
                    .order("created_at", desc=True)
                    .limit(limit)
                    .execute()
                )
                return [self._row_to_classification(r) for r in resp.data or []]
            except Exception:
                if not self._allow_local:
                    return []

        data = [c for c in self._load_classifications() if c.get("user_id") == user_id]
        return [self._row_to_classification(row) for row in data[:limit]]

    def get_classification_by_id(self, user_id: str, classification_id: str) -> Optional[Classification]:
        if self._enabled:
            try:
                resp = (
                    self._data_client()
                    .table("classifications")
                    .select("*")
                    .eq("user_id", user_id)
                    .eq("id", classification_id)
                    .limit(1)
                    .execute()
                )
                if resp.data:
                    return self._row_to_classification(resp.data[0])
            except Exception:
                pass
        for item in self.get_classifications(user_id, limit=100):
            if item.id == classification_id:
                return item
        return None

    @staticmethod
    def _row_to_classification(row: Dict) -> Classification:
        conf = float(row.get("confianza", 0))
        if conf > 1:
            conf /= 100
        created = row.get("created_at") or row.get("fecha")
        fecha = None
        if created:
            try:
                fecha = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
            except ValueError:
                fecha = None
        return Classification(
            id=str(row["id"]),
            user_id=str(row["user_id"]),
            imagen=row.get("imagen", ""),
            categoria=row.get("categoria", ""),
            confianza=conf,
            recomendacion=row.get("recomendacion", ""),
            impacto=row.get("impacto", ""),
            fecha=fecha,
        )

    def get_stats(self, user_id: str) -> Dict:
        items = self.get_classifications(user_id, limit=100)
        by_category: Dict[str, int] = {}
        for item in items:
            by_category[item.categoria] = by_category.get(item.categoria, 0) + 1
        return {
            "total": len(items),
            "by_category": by_category,
            "recent": [c.to_dict() for c in items[:5]],
        }
