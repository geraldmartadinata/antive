-- Antive: online storage for signed-in users of the public site.
-- Run once in Supabase: SQL Editor > New query > paste > Run.
--
-- Every row belongs to one user. Row Level Security (RLS) below is what keeps
-- people out of each other's data, so never disable it.

begin;

-- 1. One budget per user for each sample profile ("mahasiswa" or "pekerja").
create table public.budget_profiles (
  user_id    uuid        not null default auth.uid() references auth.users (id) on delete cascade,
  template   text        not null check (template in ('mahasiswa', 'pekerja')),
  nickname   text        check (char_length(nickname) between 1 and 30),
  -- Only what the user changed: flex_limit, obligations and goal.
  overrides  jsonb       check (jsonb_typeof(overrides) = 'object' and pg_column_size(overrides) <= 32768),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (user_id, template)
);

-- 2. Every want the user checked, with the decision they made.
--    "document" is the full record the app shows; the generated columns read
--    from it, so they can be filtered in SQL and can never disagree with it.
create table public.purchase_checks (
  user_id     uuid        not null default auth.uid(),
  template    text        not null,
  id          text        not null check (id ~ '^[A-Za-z0-9_-]{1,100}$'),
  document    jsonb       not null check (
                jsonb_typeof(document) = 'object'
                and document ? 'comparison'
                and document ->> 'id' = id
                and pg_column_size(document) <= 65536),
  item        text        generated always as (document ->> 'item') stored,
  price       bigint      generated always as ((document ->> 'price')::bigint) stored,
  created_on  text        generated always as (document ->> 'created_on') stored,
  action      text        generated always as (document #>> '{decision,action}') stored
              check (action in ('wait', 'skip', 'buy_cash', 'buy_installment')),
  wait_until  text        generated always as (document #>> '{decision,until}') stored,
  reason_code text        generated always as (document #>> '{decision,reason,code}') stored,
  after_wait  boolean     generated always as (coalesce((document #>> '{decision,after_wait}')::boolean, false)) stored,
  updated_at  timestamptz not null default now(),
  primary key (user_id, template, id),
  foreign key (user_id, template) references public.budget_profiles (user_id, template) on delete cascade
);

-- 3. Expenses the user logged by hand.
create table public.expenses (
  user_id     uuid        not null default auth.uid(),
  template    text        not null,
  id          text        not null check (id ~ '^[A-Za-z0-9_-]{1,100}$'),
  spent_on    date        not null,
  item        text        not null check (char_length(item) between 1 and 100),
  amount      bigint      not null check (amount between 1 and 1000000000000),
  bucket      text        not null check (bucket in ('essential', 'flexible')),
  recorded_at timestamptz not null,
  updated_at  timestamptz not null default now(),
  primary key (user_id, template, id),
  foreign key (user_id, template) references public.budget_profiles (user_id, template) on delete cascade
);

-- The server sets updated_at, whatever the browser sends.
create function public.antive_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at := now();
  return new;
end $$;

create trigger touch before insert or update on public.budget_profiles for each row execute function public.antive_touch();
create trigger touch before insert or update on public.purchase_checks for each row execute function public.antive_touch();
create trigger touch before insert or update on public.expenses        for each row execute function public.antive_touch();

-- Security: signed-in users reach only their own rows. Visitors reach nothing.
alter table public.budget_profiles enable row level security;
alter table public.purchase_checks enable row level security;
alter table public.expenses        enable row level security;

create policy "own rows" on public.budget_profiles for all to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "own rows" on public.purchase_checks for all to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "own rows" on public.expenses for all to authenticated
  using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

revoke all on public.budget_profiles, public.purchase_checks, public.expenses from anon, authenticated;
grant select, insert, update, delete on public.budget_profiles, public.purchase_checks, public.expenses to authenticated;
revoke execute on function public.antive_touch() from public, anon, authenticated;

commit;
