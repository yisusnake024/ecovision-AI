# EcoVision AI — Supabase (guía profesional)

## Seguridad (léelo primero)

| Clave | Dónde usarla | ¿Subir a Git? |
|-------|----------------|---------------|
| `SUPABASE_ANON_KEY` | Flask (auth) y futuro frontend | **No** — solo en `.env` |
| `SUPABASE_SERVICE_ROLE_KEY` | Solo servidor (Storage, tareas admin) | **Nunca** |
| `SECRET_KEY` | Sesiones Flask | **Nunca** |

- `.env` ya está en `.gitignore`.
- Rota la **anon key** si la compartiste en chats o repos públicos.
- En producción: `SUPABASE_LOCAL_FALLBACK=false`.

---

## Paso 1 — Instalar Supabase CLI

**Qué hace:** instala la herramienta para migraciones, enlace con tu proyecto y despliegue de SQL.

```powershell
cd "C:\Users\Jesus Cardona\ecovision-ai"
npm install
npx supabase --version
```

---

## Paso 2 — Iniciar sesión y enlazar proyecto

**Qué hace:** autentica la CLI con tu cuenta y conecta la carpeta `supabase/` al proyecto remoto.

```powershell
npx supabase login
npx supabase link --project-ref szsbyzwtrdmwvokiviev
```

Te pedirá la **contraseña de la base de datos** (Dashboard → Project Settings → Database).

---

## Paso 3 — Variables de entorno

**Qué hace:** Flask lee credenciales sin hardcodearlas.

Archivo `.env` (ya preparado):

```env
SUPABASE_URL=https://szsbyzwtrdmwvokiviev.supabase.co
SUPABASE_ANON_KEY=tu-anon-key
SUPABASE_SERVICE_ROLE_KEY=tu-service-role-key
SUPABASE_STORAGE_BUCKET=waste-images
SUPABASE_ENABLED=true
USE_SUPABASE_STORAGE=true
```

Obtén la **service role** en:  
[Dashboard](https://supabase.com/dashboard/project/szsbyzwtrdmwvokiviev/settings/api) → **service_role** → Reveal.

Copia plantilla si hace falta:

```powershell
copy .env.example .env
```

---

## Paso 4 — Aplicar SQL (tablas + Storage + RLS)

**Qué hace:** crea `profiles`, `classifications`, trigger de registro, bucket `waste-images` y políticas RLS.

### Opción A — CLI (recomendado)

```powershell
npx supabase db push
```

### Opción B — Dashboard

1. [SQL Editor](https://supabase.com/dashboard/project/szsbyzwtrdmwvokiviev/sql/new)
2. Pega el contenido de `supabase/migrations/20250319120000_ecovision_initial.sql`
3. **Run**

---

## Paso 5 — Verificar conexión desde Flask

```powershell
.\venv\Scripts\Activate.ps1
python scripts/verify_supabase.py
```

---

## Paso 6 — Auth y Storage en la app

### Estructura modular

```
app/integrations/supabase/client.py   # Clientes anon / sesión / service role
app/services/supabase_service.py      # Auth, perfiles, clasificaciones
app/services/storage_service.py       # Subida a Storage o disco
supabase/migrations/                  # SQL versionado
```

### Flujo

1. **Registro/login** → Supabase Auth + tokens en sesión Flask (`sb_access_token`).
2. **Clasificación** → insert en `classifications` (RLS con JWT del usuario).
3. **Imagen** → si `USE_SUPABASE_STORAGE=true` y hay service role → bucket `waste-images/{user_id}/...`.

### Activar Storage en la nube

Cuando tengas `SUPABASE_SERVICE_ROLE_KEY` en `.env`:

```env
USE_SUPABASE_STORAGE=true
```

Reinicia Flask:

```powershell
flask run --debug
```

---

## Paso 7 — Autenticación futura (OAuth)

En Dashboard → **Authentication** → **Providers** activa Google/GitHub.

En Flask, tras OAuth redirect, guarda sesión con:

```python
SupabaseService.persist_session(auth_response)
```

Los tokens en sesión ya están preparados en `supabase_service.py`.

---

## Comandos útiles

```powershell
npx supabase status          # estado local (si usas supabase start)
npx supabase db diff         # generar migración desde cambios
npx supabase migration list  # migraciones aplicadas
npm run db:push              # atajo definido en package.json
```

---

## Solución de problemas

| Error | Acción |
|-------|--------|
| `relation "profiles" does not exist` | Ejecuta la migración SQL (paso 4) |
| Storage upload falla | Añade `SUPABASE_SERVICE_ROLE_KEY` y `USE_SUPABASE_STORAGE=true` |
| Login OK pero sin datos | Revisa RLS; confirma tokens en sesión (logout/login) |
| Email no confirmado | Dashboard → Auth → desactiva “Confirm email” en desarrollo |
