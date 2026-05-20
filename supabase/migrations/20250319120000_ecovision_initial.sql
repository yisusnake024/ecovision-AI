-- EcoVision AI — esquema inicial
-- Ejecutar con: supabase db push   (proyecto enlazado)
-- o pegar en SQL Editor del Dashboard

-- Perfil vinculado a auth.users
create table if not exists public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    email text not null,
    nombre text not null default '',
    created_at timestamptz not null default timezone('utc', now()),
    updated_at timestamptz not null default timezone('utc', now())
);

comment on table public.profiles is 'Datos públicos del usuario (extiende Supabase Auth)';

-- Clasificaciones de residuos
create table if not exists public.classifications (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    imagen text not null,
    storage_path text,
    categoria text not null,
    confianza real not null check (confianza >= 0 and confianza <= 1),
    recomendacion text not null default '',
    impacto text not null default '',
    created_at timestamptz not null default timezone('utc', now())
);

create index if not exists idx_classifications_user_created
    on public.classifications (user_id, created_at desc);

comment on table public.classifications is 'Historial de detecciones IA por usuario';

-- Trigger: crear perfil al registrarse
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into public.profiles (id, email, nombre)
    values (
        new.id,
        new.email,
        coalesce(new.raw_user_meta_data ->> 'nombre', split_part(new.email, '@', 1))
    )
    on conflict (id) do update
        set email = excluded.email,
            updated_at = timezone('utc', now());
    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- RLS
alter table public.profiles enable row level security;
alter table public.classifications enable row level security;

drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own"
    on public.profiles for select
    using (auth.uid() = id);

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own"
    on public.profiles for update
    using (auth.uid() = id);

drop policy if exists "classifications_select_own" on public.classifications;
create policy "classifications_select_own"
    on public.classifications for select
    using (auth.uid() = user_id);

drop policy if exists "classifications_insert_own" on public.classifications;
create policy "classifications_insert_own"
    on public.classifications for insert
    with check (auth.uid() = user_id);

drop policy if exists "classifications_delete_own" on public.classifications;
create policy "classifications_delete_own"
    on public.classifications for delete
    using (auth.uid() = user_id);

-- Bucket de imágenes (público lectura; escritura vía service role desde Flask)
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'waste-images',
    'waste-images',
    true,
    16777216,
    array['image/png', 'image/jpeg', 'image/jpg', 'image/webp']
)
on conflict (id) do update
    set public = excluded.public,
        file_size_limit = excluded.file_size_limit,
        allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "waste_images_public_read" on storage.objects;
create policy "waste_images_public_read"
    on storage.objects for select
    using (bucket_id = 'waste-images');

drop policy if exists "waste_images_auth_upload" on storage.objects;
create policy "waste_images_auth_upload"
    on storage.objects for insert
    with check (
        bucket_id = 'waste-images'
        and auth.role() = 'authenticated'
        and (storage.foldername(name))[1] = auth.uid()::text
    );
