-- Antive: limits and revocation for accounts and shared wishes.
-- Run once in Supabase after 20261225020000_antive_own_budget.sql.

begin;

-- 1. A person who leaves or is removed must not get back in with the old invite link.
--    The owner gets a new link the next time they press "Undang".
create or replace function antive_private.after_member_left() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform 1 from public.shared_wishes where id = old.wish_id for update;
  if not found then return null; end if; -- the whole wish is being deleted
  if not exists (select 1 from public.shared_wish_members where wish_id = old.wish_id) then
    delete from public.shared_wishes where id = old.wish_id;
    return null;
  end if;
  update public.shared_wishes set invite_code = null, invite_expires_at = null where id = old.wish_id;
  if old.role = 'owner' then
    update public.shared_wish_members set role = 'owner'
    where wish_id = old.wish_id and user_id = (
      select user_id from public.shared_wish_members where wish_id = old.wish_id order by joined_at, user_id limit 1);
  end if;
  return null;
end $$;

-- 2. Names tell members apart in the savings log, so two members cannot use the same one.
--    Invisible characters and odd spacing are cleaned first: they would make two different names look equal.
create function antive_private.plain_name(raw text) returns text
language sql immutable set search_path = '' as $$
  select btrim(regexp_replace(regexp_replace(normalize(raw, NFKC),
    '[[:cntrl:]\u00AD\u115F\u1160\u200B-\u200F\u202A-\u202E\u2060-\u2069\u3164\uFEFF]', '', 'g'), '\s+', ' ', 'g'))
$$;

create or replace function public.join_shared_wish(code text, my_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); found_id uuid; plain text := antive_private.plain_name(my_name);
begin
  if me is null then raise exception 'signin'; end if;
  perform pg_advisory_xact_lock(hashtextextended(me::text, 0));
  select w.id into found_id from public.shared_wishes w
    where w.invite_code = code and w.invite_expires_at > now() for update; -- one join at a time, so the limit holds
  if found_id is null then raise exception 'invite_invalid'; end if;
  if antive_private.has_role(found_id, 'member') then return found_id; end if;
  if not antive_private.is_open(found_id) then raise exception 'invite_invalid'; end if; -- bought or let go
  if (select count(*) from public.shared_wish_members where wish_id = found_id) >= 10 then raise exception 'wish_full'; end if;
  if (select count(*) from public.shared_wish_members where user_id = me) >= 20 then raise exception 'too_many_wishes'; end if;
  if lower(plain) in ('kamu', 'you', 'mantan anggota', 'former member', 'former members') -- words the app itself shows
    or exists (select 1 from public.shared_wish_members m
      where m.wish_id = found_id and lower(antive_private.plain_name(m.display_name)) = lower(plain)) then
    raise exception 'name_taken';
  end if;
  insert into public.shared_wish_members (wish_id, user_id, display_name) values (found_id, me, plain);
  return found_id;
end $$;

create or replace function public.create_shared_wish(wish_name text, wish_target bigint, my_name text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); made uuid;
begin
  if me is null then raise exception 'signin'; end if;
  perform pg_advisory_xact_lock(hashtextextended(me::text, 0));
  if (select count(*) from public.shared_wish_members where user_id = me) >= 20 then raise exception 'too_many_wishes'; end if;
  insert into public.shared_wishes (name, target) values (btrim(wish_name), wish_target) returning id into made;
  insert into public.shared_wish_members (wish_id, user_id, display_name, role)
    values (made, me, antive_private.plain_name(my_name), 'owner');
  return made;
end $$;

-- 3. Limits far above normal use. Without them one account could fill the database for everyone.
--    The lock makes parallel requests of one person count one after another.
create function antive_private.limit_wish_entries() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(hashtextextended((select auth.uid())::text, 0));
  if exists (select 1 from (select distinct wish_id from added) a
      where (select count(*) from public.shared_wish_entries e
             where e.wish_id = a.wish_id and e.user_id = (select auth.uid())) > 300) then
    raise exception 'too_many_entries';
  end if;
  return null;
end $$;
create trigger limit_wish_entries after insert on public.shared_wish_entries
  referencing new table as added for each statement execute function antive_private.limit_wish_entries();

create function antive_private.limit_own_rows() returns trigger
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); total bigint; bytes bigint := 0;
begin
  perform pg_advisory_xact_lock(hashtextextended(me::text, 0));
  if tg_table_name = 'purchase_checks' then
    select count(*), coalesce(sum(pg_column_size(document)), 0) into total, bytes from public.purchase_checks where user_id = me;
  else
    select count(*) into total from public.expenses where user_id = me;
  end if;
  if total > 10000 or bytes > 20 * 1024 * 1024 then raise exception 'too_many_rows'; end if;
  return null;
end $$;
create trigger limit_own_rows after insert on public.purchase_checks for each statement execute function antive_private.limit_own_rows();
create trigger limit_own_rows after insert on public.expenses        for each statement execute function antive_private.limit_own_rows();

revoke execute on function antive_private.plain_name(text), antive_private.limit_wish_entries(), antive_private.limit_own_rows()
  from public, anon, authenticated;

commit;
