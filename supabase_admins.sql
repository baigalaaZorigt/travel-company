-- =====================================================
-- Админуудын хүснэгт (Supabase / PostgreSQL)
-- Supabase → SQL Editor дээр хуулж тавиад "Run" дарна.
-- Админ нэмэхдээ терминалд:  python3 create_admin.py
-- =====================================================

create table if not exists public.admins (
  id            bigint generated always as identity primary key,
  username      text not null unique,          -- Нэвтрэх нэр
  password_hash text not null,                 -- Шифрлэсэн нууц үг (жинхэнэ нууц үг хадгалагдахгүй)
  created_at    timestamptz not null default now()
);

-- Хамгаалалт асаах. Ямар ч дүрэм (policy) нэмээгүй тул
-- вэбсайтын зочид энэ хүснэгтийг огт харж чадахгүй.
-- Зөвхөн сервер дээрх нууц (secret) түлхүүрээр хандана.
alter table public.admins enable row level security;
revoke all on public.admins from anon, authenticated;
