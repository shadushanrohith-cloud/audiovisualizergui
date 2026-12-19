-- VOXY Supabase setup. Paste into SQL Editor and Run. Safe to run again.

-- 1) profiles table (rename the old columns if they exist)
create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  plan text not null default 'free' check (plan in ('free', 'pro')),
  uploads_used integer not null default 0,
  uploads_limit integer not null default 3,
  username text,
  created_at timestamptz not null default now()
);

do $$
begin
  if exists (select 1 from information_schema.columns
             where table_schema = 'public' and table_name = 'profiles' and column_name = 'id') then
    alter table public.profiles rename column id to user_id;
  end if;
  if exists (select 1 from information_schema.columns
             where table_schema = 'public' and table_name = 'profiles' and column_name = 'generations_used') then
    alter table public.profiles rename column generations_used to uploads_used;
  end if;
end $$;

alter table public.profiles add column if not exists uploads_limit integer not null default 3;
alter table public.profiles add column if not exists username text;

-- usernames: lowercase letters, numbers and _, 3 to 20 characters, unique
alter table public.profiles drop constraint if exists profiles_username_format;
alter table public.profiles add constraint profiles_username_format
  check (username is null or username ~ '^[a-z0-9_]{3,20}$');
create unique index if not exists profiles_username_key on public.profiles (username);

-- 2) Row Level Security: a user can only READ their own row, never change it
alter table public.profiles enable row level security;
drop policy if exists "read own profile" on public.profiles;
create policy "read own profile" on public.profiles
  for select to authenticated using (auth.uid() = user_id);

revoke all on public.profiles from anon, authenticated;
grant select on public.profiles to authenticated;
grant all on public.profiles to service_role;
grant usage on schema public to authenticated, service_role;

-- 3) every new sign-up gets a profile, with the username they typed
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (user_id, username)
  values (new.id, lower(nullif(btrim(new.raw_user_meta_data->>'username'), '')))
  on conflict (user_id) do nothing;
  return new;
end; $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- profiles for users that already exist
insert into public.profiles (user_id) select id from auth.users on conflict do nothing;

-- 4) use one upload. true = allowed. false = Free plan and the limit is reached.
drop function if exists public.use_generation();
drop function if exists public.activate_pro_demo();

create or replace function public.use_upload()
returns boolean language plpgsql security definer set search_path = '' as $$
declare p public.profiles;
begin
  if auth.uid() is null then raise exception 'not logged in'; end if;
  insert into public.profiles (user_id) values (auth.uid()) on conflict do nothing;
  select * into p from public.profiles where user_id = auth.uid() for update;
  if p.plan = 'free' and p.uploads_used >= p.uploads_limit then
    return false;
  end if;
  update public.profiles set uploads_used = uploads_used + 1 where user_id = auth.uid();
  return true;
end; $$;

revoke all on function public.use_upload() from public, anon;
grant execute on function public.use_upload() to authenticated;

-- Pro is set by hand: Table Editor > profiles > change plan to 'pro'.
