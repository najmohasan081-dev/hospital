-- ============================================================
-- CarePlus Hospital Management System - Supabase Schema
-- Run this in the Supabase SQL Editor (Dashboard -> SQL Editor).
-- Tables are created with RLS DISABLED so the anon key can
-- read/write them directly from the Flask app.
-- ============================================================

-- USERS (admin login)
create table if not exists public.users (
    id            bigint generated always as identity primary key,
    username      text not null unique,
    password_hash text not null,
    created_at    timestamptz not null default now()
);

-- PATIENTS
create table if not exists public.patients (
    id         bigint generated always as identity primary key,
    name       text not null,
    gender     text,
    age        text,
    phone      text,
    email      text,
    address    text,
    created_at timestamptz not null default now()
);

-- DOCTORS
create table if not exists public.doctors (
    id             bigint generated always as identity primary key,
    name           text not null,
    specialization text,
    phone          text,
    email          text,
    created_at     timestamptz not null default now()
);

-- APPOINTMENTS
create table if not exists public.appointments (
    id         bigint generated always as identity primary key,
    patient_id bigint not null,
    doctor_id  bigint not null,
    date       text,
    time       text,
    reason     text,
    status     text,
    created_at timestamptz not null default now()
);

-- LABORATORY TESTS
create table if not exists public.laboratory_tests (
    id          bigint generated always as identity primary key,
    patient_id  bigint not null,
    doctor_id   bigint,
    test_name   text not null,
    test_date   text,
    result      text,
    normal_range text,
    status      text,
    created_at  timestamptz not null default now()
);

-- PRESCRIPTIONS
create table if not exists public.prescriptions (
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

-- MEDICAL RECORDS
create table if not exists public.medical_records (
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

-- PAYMENTS (billing)
create table if not exists public.payments (
    id         bigint generated always as identity primary key,
    patient_id bigint not null,
    service    text,
    amount     numeric not null default 0,
    status     text,
    date       text,
    created_at timestamptz not null default now()
);

-- DEPARTMENTS
create table if not exists public.departments (
    id          bigint generated always as identity primary key,
    name        text not null,
    description text
);

-- SERVICES
create table if not exists public.services (
    id          bigint generated always as identity primary key,
    name        text not null,
    description text,
    price       numeric not null default 0
);

-- SEED: default admin user (admin / admin123)
insert into public.users (username, password_hash)
values (
    'admin',
    'scrypt:32768:8:1$x6gTY1cQzrGn2n8N$be6da7ce07a897e52e3bd21446fe1cd47f002ffa795a163f31402c32dd8a3af21bfc0cabfa103e782ba9fd16b77155d44290baf44c09f51db0e001d8b60c21e9'
);

-- SEED: starter doctor
insert into public.doctors (name, specialization, phone, email)
values ('Dr. Ahmed Hassan', 'General Medicine', '0612345678', 'ahmed@gmail.com');

-- GRANTS: allow the anon (public) key to use these tables
grant usage on schema public to anon, authenticated;
grant all on all tables in schema public to anon;
grant all on all tables in schema public to authenticated;
grant all on all sequences in schema public to anon, authenticated;
