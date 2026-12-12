-- ORBIT account data. Run this in Supabase SQL Editor.
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  interests text[] not null default '{}',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.bookmarks (
  user_id uuid not null references auth.users(id) on delete cascade,
  article_id text not null,
  created_at timestamptz not null default now(),
  primary key(user_id, article_id)
);
create table if not exists public.article_views (
  id bigint generated always as identity primary key,
  article_id text not null,
  viewed_at timestamptz not null default now()
);
alter table public.profiles enable row level security;
alter table public.bookmarks enable row level security;
alter table public.article_views enable row level security;
create policy "profiles are readable by owner" on public.profiles for select using (auth.uid() = id);
create policy "profiles are insertable by owner" on public.profiles for insert with check (auth.uid() = id);
create policy "profiles are updatable by owner" on public.profiles for update using (auth.uid() = id);
create policy "bookmarks are readable by owner" on public.bookmarks for select using (auth.uid() = user_id);
create policy "bookmarks are insertable by owner" on public.bookmarks for insert with check (auth.uid() = user_id);
create policy "bookmarks are deletable by owner" on public.bookmarks for delete using (auth.uid() = user_id);
create policy "anyone can record article views" on public.article_views for insert with check (true);
create policy "views are readable" on public.article_views for select using (true);
