"""Fábrica de clientes Supabase (anon, sesión de usuario, service role)."""
from __future__ import annotations

from typing import Optional

from supabase import Client, create_client


class SupabaseClients:
    """Centraliza clientes Supabase según el contexto de la petición."""

    def __init__(
        self,
        url: str,
        anon_key: str,
        service_role_key: str = "",
    ):
        self.url = (url or "").rstrip("/")
        self.anon_key = anon_key or ""
        self.service_role_key = service_role_key or ""
        self._anon: Optional[Client] = None
        self._admin: Optional[Client] = None

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.anon_key and "tu-proyecto" not in self.url)

    @property
    def has_service_role(self) -> bool:
        key = (self.service_role_key or "").strip()
        return bool(key) and "tu-service" not in key.lower() and len(key) > 20

    def anon(self) -> Client:
        if not self.is_configured:
            raise RuntimeError("Supabase no está configurado (SUPABASE_URL / SUPABASE_ANON_KEY).")
        if self._anon is None:
            self._anon = create_client(self.url, self.anon_key)
        return self._anon

    def admin(self) -> Client:
        """Cliente con service role — solo servidor, nunca exponer al navegador."""
        if not self.has_service_role:
            raise RuntimeError(
                "SUPABASE_SERVICE_ROLE_KEY no configurada. "
                "Obtén la clave en Dashboard → Settings → API."
            )
        if self._admin is None:
            self._admin = create_client(self.url, self.service_role_key)
        return self._admin

    def for_session(self, access_token: str, refresh_token: str = "") -> Client:
        """Cliente con JWT del usuario (respeta RLS)."""
        client = create_client(self.url, self.anon_key)
        if access_token:
            client.auth.set_session(access_token, refresh_token or access_token)
        return client
