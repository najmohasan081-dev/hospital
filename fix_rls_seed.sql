-- ============================================================
-- CarePlus Hospital Management - RLS fix + seed
-- Run this in the Supabase SQL Editor (Dashboard -> SQL Editor).
-- It disables Row Level Security (the tables created via the
-- Table Editor have RLS enabled, which blocks the anon key)
-- and re-seeds the default admin user and starter doctor.
-- ============================================================

-- 1) Disable RLS on every table used by the app
alter table public.users            disable row level security;
alter table public.patients         disable row level security;
alter table public.doctors          disable row level security;
alter table public.appointments     disable row level security;
alter table public.laboratory_tests disable row level security;
alter table public.prescriptions    disable row level security;
alter table public.medical_records  disable row level security;
alter table public.payments         disable row level security;
alter table public.departments      disable row level security;
alter table public.services         disable row level security;

-- 2) Make sure anon/authenticated roles have full access
grant usage on schema public to anon, authenticated;
grant all on all tables in schema public to anon;
grant all on all tables in schema public to authenticated;
grant all on all sequences in schema public to anon, authenticated;

-- 3) Seed the default admin user (admin / admin123)
insert into public.users (username, password_hash)
values (
    'admin',
    'scrypt:32768:8:1$x6gTY1cQzrGn2n8N$be6da7ce07a897e52e3bd21446fe1cd47f002ffa795a163f31402c32dd8a3af21bfc0cabfa103e782ba9fd16b77155d44290baf44c09f51db0e001d8b60c21e9'
)
on conflict (username) do nothing;

-- 4) Seed the starter doctor
insert into public.doctors (name, specialization, phone, email)
values ('Dr. Ahmed Hassan', 'General Medicine', '0612345678', 'ahmed@gmail.com');