-- Antive: shared wishes ("Bareng") and account deletion.
-- Run once in Supabase after 20261225000000_antive_cloud.sql.
--
-- A shared wish is a record of who saved how much. It never holds or moves money.
-- Only members can open a wish. People join through an invite link made by the owner.

begin;

create table public.shared_wishes (
  id                uuid        primary key default gen_random_uuid(),
  name              text        not null check (char_length(btrim(name)) between 1 and 60),
  target            bigint      not null check (target between 1 and 1000000000000),
  status            text        not null default 'saving' check (status in ('saving', 'bought', 'let_go')),
  invite_code       text        unique,
  invite_expires_at timestamptz,
  created_at        timestamptz not null default now()
);

create table public.shared_wish_members (
  wish_id      uuid        not null references public.shared_wishes (id) on delete cascade,
  user_id      uuid        not null references auth.users (id) on delete cascade,
  display_name text        not null check (char_length(btrim(display_name)) between 1 and 30),
  role         text        not null default 'member' check (role in ('owner', 'member')),
  joined_at    timestamptz not null default now(),
  primary key (wish_id, user_id)
);
create unique index one_owner_per_wish on public.shared_wish_members (wish_id) where role = 'owner';
create index on public.shared_wish_members (user_id);

-- When someone deletes their account the amount stays in the total, without their identity.
create table public.shared_wish_entries (
  id         uuid        primary key,
  wish_id    uuid        not null references public.shared_wishes (id) on delete cascade,
  user_id    uuid        default auth.uid() references auth.users (id) on delete set null,
  amount     bigint      not null check (amount between 1 and 1000000000000),
  note       text        check (char_length(note) <= 100),
  created_at timestamptz not null default now()
);
create index on public.shared_wish_entries (wish_id, created_at);
create index on public.shared_wish_entries (user_id);

-- Helpers live outside "public" so they are not reachable through the API.
-- They run as the table owner, which also keeps the policies from calling themselves.
create schema antive_private;
revoke all on schema antive_private from public;
grant usage on schema antive_private to authenticated;

create function antive_private.has_role(wish uuid, needed text) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.shared_wish_members m
    where m.wish_id = wish and m.user_id = (select auth.uid()) and (needed = 'member' or m.role = needed))
$$;

create function antive_private.is_open(wish uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.shared_wishes w where w.id = wish and w.status = 'saving')
$$;

-- A wish always has exactly one owner. If the owner leaves, the longest-standing member takes over;
-- if nobody is left, the wish is deleted.
create function antive_private.after_member_left() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from public.shared_wishes where id = old.wish_id for update;
  if not found then return null; end if; -- the whole wish is being deleted
  if not exists (select 1 from public.shared_wish_members where wish_id = old.wish_id) then
    delete from public.shared_wishes where id = old.wish_id;
  elsif old.role = 'owner' then
    update public.shared_wish_members set role = 'owner'
    where wish_id = old.wish_id and user_id = (
      select user_id from public.shared_wish_members where wish_id = old.wish_id order by joined_at, user_id limit 1);
  end if;
  return null;
end $$;
create trigger after_member_left after delete on public.shared_wish_members
  for each row execute function antive_private.after_member_left();

-- A deleted account takes its notes with it; only the amount stays.
create function antive_private.forget_note() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.user_id is null then new.note := null; end if;
  return new;
end $$;
create trigger forget_note before update of user_id on public.shared_wish_entries
  for each row execute function antive_private.forget_note();

-- Row Level Security: members only.
alter table public.shared_wishes       enable row level security;
alter table public.shared_wish_members enable row level security;
alter table public.shared_wish_entries enable row level security;

create policy "members read"  on public.shared_wishes for select to authenticated using (antive_private.has_role(id, 'member'));
create policy "owner edits"   on public.shared_wishes for update to authenticated
  using (antive_private.has_role(id, 'owner')) with check (antive_private.has_role(id, 'owner'));
create policy "owner deletes" on public.shared_wishes for delete to authenticated using (antive_private.has_role(id, 'owner'));

create policy "members read" on public.shared_wish_members for select to authenticated using (antive_private.has_role(wish_id, 'member'));
create policy "leave, or owner removes" on public.shared_wish_members for delete to authenticated
  using (user_id = (select auth.uid()) or antive_private.has_role(wish_id, 'owner'));

create policy "members read" on public.shared_wish_entries for select to authenticated using (antive_private.has_role(wish_id, 'member'));
create policy "members add their own" on public.shared_wish_entries for insert to authenticated
  with check (user_id = (select auth.uid()) and antive_private.has_role(wish_id, 'member') and antive_private.is_open(wish_id));
create policy "members undo their own" on public.shared_wish_entries for delete to authenticated
  using (user_id = (select auth.uid()) and antive_private.has_role(wish_id, 'member') and antive_private.is_open(wish_id));

-- Column grants: the invite code is not readable, and wishes and members are only added by the functions below.
revoke all on public.shared_wishes, public.shared_wish_members, public.shared_wish_entries from anon, authenticated;
grant select (id, name, target, status, created_at), update (name, target, status), delete on public.shared_wishes to authenticated;
grant select, delete on public.shared_wish_members to authenticated;
grant select, delete, insert (id, wish_id, amount, note) on public.shared_wish_entries to authenticated;

-- Functions the app calls.
create function public.create_shared_wish(wish_name text, wish_target bigint, my_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); made uuid;
begin
  if me is null then raise exception 'signin'; end if;
  perform pg_advisory_xact_lock(hashtextextended(me::text, 0));
  if (select count(*) from public.shared_wish_members where user_id = me) >= 20 then raise exception 'too_many_wishes'; end if;
  insert into public.shared_wishes (name, target) values (btrim(wish_name), wish_target) returning id into made;
  insert into public.shared_wish_members (wish_id, user_id, display_name, role) values (made, me, btrim(my_name), 'owner');
  return made;
end $$;

-- Links last 7 days. "renew" makes a new link and stops the old one.
create function public.shared_wish_invite(wish uuid, renew boolean default false)
returns table (code text, expires_at timestamptz)
language plpgsql security definer set search_path = '' as $$
begin
  if not antive_private.has_role(wish, 'owner') then raise exception 'not_owner'; end if;
  update public.shared_wishes w
    set invite_code = replace(gen_random_uuid()::text, '-', ''), invite_expires_at = now() + interval '7 days'
    where w.id = wish and (renew or w.invite_code is null or w.invite_expires_at < now() + interval '1 day');
  return query select w.invite_code, w.invite_expires_at from public.shared_wishes w where w.id = wish;
end $$;

-- What an invited person sees before joining.
create function public.preview_shared_wish(code text)
returns table (id uuid, name text, target bigint, owner_name text, members bigint, joined boolean)
language sql stable security definer set search_path = '' as $$
  select w.id, w.name, w.target,
    (select m.display_name from public.shared_wish_members m where m.wish_id = w.id and m.role = 'owner'),
    (select count(*) from public.shared_wish_members m where m.wish_id = w.id),
    antive_private.has_role(w.id, 'member')
  from public.shared_wishes w
  where (select auth.uid()) is not null and w.invite_code = code and w.invite_expires_at > now()
$$;

create function public.join_shared_wish(code text, my_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); found_id uuid;
begin
  if me is null then raise exception 'signin'; end if;
  perform pg_advisory_xact_lock(hashtextextended(me::text, 0));
  select w.id into found_id from public.shared_wishes w
    where w.invite_code = code and w.invite_expires_at > now() for update; -- one join at a time, so the limit holds
  if found_id is null then raise exception 'invite_invalid'; end if;
  if antive_private.has_role(found_id, 'member') then return found_id; end if;
  if (select count(*) from public.shared_wish_members where wish_id = found_id) >= 10 then raise exception 'wish_full'; end if;
  if (select count(*) from public.shared_wish_members where user_id = me) >= 20 then raise exception 'too_many_wishes'; end if;
  insert into public.shared_wish_members (wish_id, user_id, display_name) values (found_id, me, btrim(my_name));
  return found_id;
end $$;

-- Deletes the caller's sign-in and, through the foreign keys, everything they saved.
create function public.delete_my_account() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'signin'; end if;
  delete from auth.users where id = auth.uid();
end $$;

revoke execute on function antive_private.has_role(uuid, text), antive_private.is_open(uuid), antive_private.after_member_left(), antive_private.forget_note(),
  public.create_shared_wish(text, bigint, text), public.shared_wish_invite(uuid, boolean), public.preview_shared_wish(text),
  public.join_shared_wish(text, text), public.delete_my_account() from public, anon;
grant execute on function antive_private.has_role(uuid, text), antive_private.is_open(uuid),
  public.create_shared_wish(text, bigint, text), public.shared_wish_invite(uuid, boolean), public.preview_shared_wish(text),
  public.join_shared_wish(text, text), public.delete_my_account() to authenticated;

commit;
