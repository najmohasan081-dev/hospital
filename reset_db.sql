-- ============================================================
-- CarePlus Hospital Management System - FULL RESET
-- Run this ONCE in the Supabase SQL Editor (Dashboard -> SQL Editor).
-- Drops and recreates every table with RLS DISABLED and the
-- default seeds (admin / admin123, Dr. Ahmed Hassan).
-- ============================================================

-- 1) Drop everything (all current data is empty, nothing is lost)
drop table if exists public.users            cascade;
drop table if exists public.patients         cascade;
drop table if exists public.doctors          cascade;
drop table if exists public.appointments     cascade;
drop table if exists public.laboratory_tests cascade;
drop table if exists public.prescriptions    cascade;
drop table if exists public.medical_records  cascade;
drop table if exists public.payments         cascade;
drop table if exists public.departments      cascade;
drop table if exists public.services         cascade;

-- 2) Recreate with a clean schema
create table public.users (
    id            bigint generated always as identity primary key,
    username      text not null unique,
    password_hash text not null,
    created_at    timestamptz not null default now()
);

create table public.patients (
    id         bigint generated always as identity primary key,
    name       text not null,
    gender     text,
    age        text,
    phone      text,
    email      text,
    address    text,
    created_at timestamptz not null default now()
);

create table public.doctors (
    id             bigint generated always as identity primary key,
    name           text not null,
    specialization text,
    phone          text,
    email          text,
    created_at     timestamptz not null default now()
);

create table public.appointments (
    id         bigint generated always as identity primary key,
    patient_id bigint not null,
    doctor_id  bigint not null,
    date       text,
    time       text,
    reason     text,
    status     text,
    created_at timestamptz not null default now()
);

create table public.laboratory_tests (
    id           bigint generated always as identity primary key,
    patient_id   bigint not null,
    doctor_id    bigint,
    test_name    text not null,
    test_date    text,
    result       text,
    normal_range text,
    status       text,
    created_at   timestamptz not null default now()
);

create table public.prescriptions (
    id           bigint generated always as identity primary key,
    patient_id   bigint not null,
    doctor_id    bigint,
    medicine     text not null,
    dosage       text,
    duration     text,
    instructions text,
    date         text,
    created_at   timestamptz not null default now()
);

create table public.medical_records (
    id         bigint generated always as identity primary key,
    patient_id bigint not null,
    doctor_id  bigint,
    diagnosis  text,
    symptoms   text,
    treatment  text,
    notes      text,
    date       text,
    created_at timestamptz not null default now()
);

create table public.payments (
    id         bigint generated always as identity primary key,
    patient_id bigint not null,
    service    text,
    amount     numeric not null default 0,
    status     text,
    date       text,
    created_at timestamptz not null default now()
);

create table public.departments (
    id          bigint generated always as identity primary key,
    name        text not null,
    description text
);

create table public.services (
    id          bigint generated always as identity primary key,
    name        text not null,
    description text,
    price       numeric not null default 0
);

-- 3) Disable Row Level Security (required for the anon key to work)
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

-- 4) Grants for the anon / authenticated roles
grant usage on schema public to anon, authenticated;
grant all on all tables in schema public to anon;
grant all on all tables in schema public to authenticated;
grant all on all sequences in schema public to anon, authenticated;

-- 5) Seeds
insert into public.users (username, password_hash)
values ('admin', 'scrypt:32768:8:1$x6gTY1cQzrGn2n8N$be6da7ce07a897e52e3bd21446fe1cd47f002ffa795a163f31402c32dd8a3af21bfc0cabfa103e782ba9fd16b77155d44290baf44c09f51db0e001d8b60c21e9');

insert into public.doctors (name, specialization, phone, email)
values ('Dr. Ahmed Hassan', 'General Medicine', '0612345678', 'ahmed@gmail.com');