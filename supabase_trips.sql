-- =====================================================
-- Аяллын мэдээллийн хүснэгт (Supabase / PostgreSQL)
-- Supabase → SQL Editor дээр хуулж тавиад "Run" дарна.
-- =====================================================

-- 1. Хүснэгт үүсгэх
create table if not exists public.trips (
  id          bigint generated always as identity primary key,  -- Автоматаар өсөх дугаар
  name        text        not null,                              -- Аяллын нэр
  days        integer     not null check (days > 0),             -- Хэдэн хоног (0-ээс их)
  price       numeric(12, 2) not null check (price >= 0),        -- Үнэ (төгрөгөөр)
  description text,                                              -- Товч тайлбар
  created_at  timestamptz not null default now()                 -- Бүртгэсэн огноо
);

-- 2. Жишээ 3 аялал оруулах
insert into public.trips (name, days, price, description) values
  ('Говийн гайхамшиг',     7, 2500000, 'Хонгорын элс, Ёлын ам, Баянзагаар аялж, тэмээ унана.'),
  ('Хөвсгөл нуурын амралт', 5, 1800000, 'Цэнгэг усан нуурын эрэг дээр завиар зугаалж, морь унана.'),
  ('Тэрэлжийн амралт',     2,  450000, 'Улаанбаатараас ойрхон, Мэлхий хад үзэж, гэрт хононо.');

-- 3. Хамгаалалт асаах (Row Level Security)
-- Асаасны дараа ямар ч дүрэм (policy) байхгүй бол хэн ч өгөгдөлд хүрч чадахгүй.
alter table public.trips enable row level security;

-- 4. Зөвхөн УНШИХ эрх өгөх дүрэм
-- Вэбсайтаар зочилсон хүн аяллын жагсаалтыг харж чадна,
-- гэхдээ нэмэх, засах, устгах боломжгүй.
create policy "Хүн бүр аялал харах боломжтой"
  on public.trips
  for select
  to anon, authenticated
  using (true);

-- Анхаар: insert / update / delete хийх дүрэм зориуд нэмээгүй.
-- Тиймээс өгөгдлийг зөвхөн Supabase-ийн самбар (Table Editor)
-- эсвэл нууц "service_role" түлхүүрээр л өөрчилнө.
