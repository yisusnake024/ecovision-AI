"""Verifica conexión con Supabase (ejecutar desde la raíz del proyecto)."""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    url = os.getenv("SUPABASE_URL", "")
    anon = os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_KEY", "")
    service = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

    print("EcoVision AI — verificación Supabase\n")
    print(f"  URL configurada: {'sí' if url and 'tu-proyecto' not in url else 'no'}")
    print(f"  Anon key:        {'sí' if anon else 'no'}")
    print(f"  Service role:    {'sí' if service and len(service) > 20 else 'no (Storage admin desactivado)'}")

    if not url or not anon:
        print("\n❌ Completa SUPABASE_URL y SUPABASE_ANON_KEY en .env")
        sys.exit(1)

    from app.integrations.supabase.client import SupabaseClients

    clients = SupabaseClients(url, anon, service)
    client = clients.anon()
    # Lectura pública mínima: comprobar que la API responde
    try:
        client.table("profiles").select("id").limit(1).execute()
        print("\n[OK] API y tabla 'profiles' accesibles.")
    except Exception as exc:
        msg = str(exc).lower()
        if "profiles" in msg or "pgrst205" in msg or "does not exist" in msg or "relation" in msg:
            print("\n[AVISO] Conexion OK, pero faltan tablas.")
            print("        Ejecuta: npx supabase db push")
            print("        O pega supabase/migrations/20250319120000_ecovision_initial.sql en el SQL Editor.")
        else:
            print(f"\n[AVISO] {exc}")

    if clients.has_service_role:
        try:
            buckets = clients.admin().storage.list_buckets()
            names = [getattr(b, "name", b.get("name", "?")) for b in (buckets or [])]
            print(f"[OK] Storage - buckets: {names or '(ninguno)'}")
        except Exception as exc:
            print(f"[AVISO] Storage: {exc}")
    else:
        print("\n[INFO] Anade SUPABASE_SERVICE_ROLE_KEY para Storage desde Flask.")

    print("\nListo.")


if __name__ == "__main__":
    main()
