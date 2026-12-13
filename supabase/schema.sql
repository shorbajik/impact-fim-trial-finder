-- IMPACT-FIM Trial Finder: database for the hosted version.
-- Paste into Supabase > SQL Editor > New query, edit the last line, and run once.

-- Who may sign in, and what they may do.
--   owner / editor: everything, including deleting
--   contributor:    screen, extract, edit, remove from the sheet
--   viewer:         read only
create table if not exists public.members (
  email text primary key,
  name  text,
  role  text not null default 'contributor'
        check (role in ('owner', 'editor', 'contributor', 'viewer'))
);

-- Shared team data: one row per document (screening decision, review, extraction, sources, sheet flag).
create table if not exists public.docs (
  coll       text not null check (coll in ('screen', 'review', 'entries', 'sources', 'sheet')),
  id         text not null,
  data       jsonb not null,
  updated_at timestamptz not null default now(),
  updated_by text default (auth.jwt() ->> 'email'),
  primary key (coll, id)
);

create or replace function public.my_role() returns text
language sql stable security definer set search_path = public as $$
  select role from public.members where lower(email) = lower(auth.jwt() ->> 'email')
$$;

alter table public.members enable row level security;
alter table public.docs    enable row level security;

drop policy if exists "members read"   on public.members;
drop policy if exists "owner manages"  on public.members;
drop policy if exists "docs read"      on public.docs;
drop policy if exists "docs insert"    on public.docs;
drop policy if exists "docs update"    on public.docs;
drop policy if exists "docs delete"    on public.docs;

create policy "members read"  on public.members for select using (public.my_role() is not null);
create policy "owner manages" on public.members for all
  using (public.my_role() = 'owner') with check (public.my_role() = 'owner');

create policy "docs read"   on public.docs for select using (public.my_role() is not null);
create policy "docs insert" on public.docs for insert
  with check (public.my_role() in ('owner', 'editor', 'contributor'));
create policy "docs update" on public.docs for update
  using (public.my_role() in ('owner', 'editor', 'contributor'))
  with check (public.my_role() in ('owner', 'editor', 'contributor'));
create policy "docs delete" on public.docs for delete using (public.my_role() in ('owner', 'editor'));

-- Partial update of one document (top-level keys), used when a reviewer edits an extraction.
create or replace function public.doc_merge(c text, i text, patch jsonb) returns void
language sql security invoker set search_path = public as $$
  insert into public.docs (coll, id, data) values (c, i, patch)
  on conflict (coll, id) do update
    set data = public.docs.data || excluded.data, updated_at = now(), updated_by = auth.jwt() ->> 'email'
$$;

-- Live updates in the page.
alter table public.docs replica identity full;
do $$ begin
  alter publication supabase_realtime add table public.docs;
exception when duplicate_object then null; end $$;

-- Add yourself as owner (edit the email and name). Add teammates the same way, or in Table Editor > members.
insert into public.members (email, name, role) values ('YOUR_EMAIL@example.edu', 'Your Name', 'owner')
on conflict (email) do update set role = excluded.role, name = excluded.name;
