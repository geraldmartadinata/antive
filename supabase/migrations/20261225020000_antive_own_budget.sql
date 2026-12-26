-- Antive: the two sample profiles are gone; every user has one budget of their own ("utama").
-- Run once in Supabase after 20261225010000_antive_shared_wishes.sql.

begin;

alter table public.budget_profiles drop constraint budget_profiles_template_check;
alter table public.budget_profiles add constraint budget_profiles_template_check check (template = 'utama') not valid;
alter table public.budget_profiles alter column template set default 'utama';

-- The whole budget: balance, income, spending limit, bills and goal, with the day it was set.
comment on column public.budget_profiles.overrides is 'Budget the user entered: as_of, set_at, balance, flex_limit, income, obligations, goal';

commit;
