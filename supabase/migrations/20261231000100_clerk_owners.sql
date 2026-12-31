-- Review in an isolated copy first. Configure the issuer separately after review.
begin;
create table idf_private.clerk_config (
  singleton boolean primary key default true check (singleton),
  issuer text not null check (issuer ~ '^https://[a-z0-9.-]+$'),
  supabase_issuer text not null check (supabase_issuer ~ '^https://[a-z0-9.-]+/auth/v1$'),
  origins text[] not null check (cardinality(origins) > 0)
);
create table idf_private.owners (
  id uuid primary key default gen_random_uuid(),
  legacy uuid unique references auth.users(id) on delete cascade,
  issuer text, subject text,
  unique (issuer, subject),
  check ((legacy is not null and legacy = id and issuer is null and subject is null)
      or (legacy is null and issuer is not null and subject is not null))
);
alter table idf_private.owners enable row level security;
alter table idf_private.clerk_config enable row level security;
revoke all on idf_private.owners, idf_private.clerk_config from public, anon, authenticated, service_role;

-- Register only UUIDs actually used by IDF. Retain deletion cascades for legacy users.
lock table public.idf_history, public.idf_saved, public.idf_report_issues in access exclusive mode;
insert into idf_private.owners(id,legacy)
  select user_id,user_id from public.idf_history union select user_id,user_id from public.idf_saved
  union select user_id,user_id from public.idf_report_issues;

create function idf_private.register_legacy() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select from idf_private.owners where id=new.user_id) then
    insert into idf_private.owners(id,legacy) values(new.user_id,new.user_id) on conflict do nothing;
  end if;
  return new;
end $$;
revoke all on function idf_private.register_legacy() from public, anon, authenticated;
alter table public.idf_history drop constraint idf_history_user_id_fkey,
  add foreign key(user_id) references idf_private.owners(id) on delete cascade;
create trigger register_owner before insert on public.idf_history
  for each row execute function idf_private.register_legacy();
alter table public.idf_saved drop constraint idf_saved_user_id_fkey,
  add foreign key(user_id) references idf_private.owners(id) on delete cascade;
create trigger register_owner before insert on public.idf_saved
  for each row execute function idf_private.register_legacy();
alter table public.idf_report_issues drop constraint idf_report_issues_user_id_fkey,
  add foreign key(user_id) references idf_private.owners(id) on delete cascade;
create trigger register_owner before insert on public.idf_report_issues
  for each row execute function idf_private.register_legacy();

create function idf_private.resolve_owner(provision boolean) returns uuid
language plpgsql security definer set search_path = '' as $$
declare
  claims jsonb := nullif(current_setting('request.jwt.claims', true),'')::jsonb;
  cfg idf_private.clerk_config;
  result uuid;
begin
  select * into cfg from idf_private.clerk_config;
  if cfg.issuer is null then return auth.uid(); end if;
  if claims->>'role' is distinct from 'authenticated' or claims->>'is_anonymous' = 'true' then return null; end if;
  if claims->>'iss' = cfg.supabase_issuer then return auth.uid(); end if;
  if claims->>'iss' = cfg.issuer and claims->>'sub' ~ '^user_[A-Za-z0-9]+$'
     and claims->>'sid' ~ '^sess_[A-Za-z0-9]+$' and claims->>'azp' = any(cfg.origins)
     and claims->>'sts' is distinct from 'pending' then
    select id into result from idf_private.owners where issuer=cfg.issuer and subject=claims->>'sub';
    if result is null and provision then
      insert into idf_private.owners(issuer,subject) values(cfg.issuer,claims->>'sub')
        on conflict (issuer,subject) do nothing;
      select id into result from idf_private.owners where issuer=cfg.issuer and subject=claims->>'sub';
    end if;
    return result;
  end if;
  return null;
end $$;
revoke all on function idf_private.resolve_owner(boolean) from public, anon, authenticated;
create function idf_private.owner_id() returns uuid language sql security definer set search_path = ''
  as $$ select idf_private.resolve_owner(false) $$;
create function idf_private.ensure_owner() returns uuid language sql security definer set search_path = ''
  as $$ select idf_private.resolve_owner(true) $$;
revoke all on function idf_private.owner_id(), idf_private.ensure_owner() from public, anon;
grant execute on function idf_private.owner_id(), idf_private.ensure_owner() to authenticated;
create function public.idf_current_owner() returns uuid language sql security invoker set search_path = ''
  as $$ select idf_private.ensure_owner() $$;
revoke all on function public.idf_current_owner() from public, anon;
grant execute on function public.idf_current_owner() to authenticated;
alter policy idf_history_owner_select on public.idf_history using ((select idf_private.owner_id()) = user_id);
alter policy idf_history_owner_insert on public.idf_history with check ((select idf_private.owner_id()) = user_id);
alter policy idf_history_owner_update on public.idf_history using ((select idf_private.owner_id()) = user_id) with check ((select idf_private.owner_id()) = user_id);
alter policy idf_history_owner_delete on public.idf_history using ((select idf_private.owner_id()) = user_id);
alter policy idf_saved_owner_select on public.idf_saved using ((select idf_private.owner_id()) = user_id);
alter policy idf_saved_owner_insert on public.idf_saved with check ((select idf_private.owner_id()) = user_id);
alter policy idf_saved_owner_update on public.idf_saved using ((select idf_private.owner_id()) = user_id) with check ((select idf_private.owner_id()) = user_id);
alter policy idf_saved_owner_delete on public.idf_saved using ((select idf_private.owner_id()) = user_id);
alter policy idf_issues_own_read on public.idf_report_issues using ((select idf_private.owner_id()) = user_id);
-- Preserve all review, deduplication and rate-limit logic. Abort on schema drift.
do $migration$
declare fn regprocedure; body text;
begin
  foreach fn in array array['idf_private.submit_issue(uuid,text,text)'::regprocedure,
                            'idf_private.submit_issue_once(uuid,text,text)'::regprocedure] loop
    body := pg_get_functiondef(fn);
    if strpos(body,'caller uuid := auth.uid();') = 0 then
      raise exception 'Unexpected feedback function';
    end if;
    execute replace(body,'caller uuid := auth.uid();','caller uuid := idf_private.owner_id();');
  end loop;
end $migration$;
commit;
