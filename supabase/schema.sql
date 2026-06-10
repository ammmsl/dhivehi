-- Dhivehi sound test — Supabase schema
-- Run this once in the Supabase SQL editor (Dashboard → SQL Editor → New query).
-- It creates the responses table and locks RLS down to INSERT-only for the
-- public/anon role: anyone with the anon key can ADD a row, nobody can READ rows
-- through the public API. The analysis script reads via the service-role key,
-- which bypasses RLS.

create table if not exists public.responses (
  id                          bigint generated always as identity primary key,
  created_at                  timestamptz not null default now(),

  -- about you (all optional)
  contact                     text,
  dialect_atoll               text,
  knows_other_dialects        text,
  other_languages             text,

  -- test 1
  t1_choice                   text check (t1_choice in ('none_found', 'found_pair')),
  t1_example                  text,

  -- test 2
  t2_vowel_length_example     text,
  t2_doubled_consonant_example text,

  -- test 3
  t3a_choice                  text check (t3a_choice in ('tune_alone', 'must_change')),
  t3a_example                 text,
  t3b_question_marker         text,

  -- test 4
  t4_choice                   text check (t4_choice in ('odd_same_meaning', 'changes_meaning')),
  t4_example                  text,

  -- test 5
  t5_dialect_notes            text,

  -- summary grid
  grid_q1                     text check (grid_q1 in ('confirmed', 'other', 'unsure')),
  grid_q2                     text check (grid_q2 in ('confirmed', 'other', 'unsure')),
  grid_q3                     text check (grid_q3 in ('confirmed', 'other', 'unsure')),
  grid_q4                     text check (grid_q4 in ('confirmed', 'other', 'unsure')),
  grid_q5                     text check (grid_q5 in ('confirmed', 'other', 'unsure')),

  final_notes                 text
);

-- Turn on Row-Level Security. With RLS on and no SELECT policy, the anon key
-- cannot read any rows.
alter table public.responses enable row level security;

-- Allow the anon (and authenticated) roles to INSERT only.
drop policy if exists "anon can insert responses" on public.responses;
create policy "anon can insert responses"
  on public.responses
  for insert
  to anon, authenticated
  with check (true);

-- NOTE: deliberately NO select/update/delete policy for anon. Reads happen only
-- via the service-role key in the local analysis script.
