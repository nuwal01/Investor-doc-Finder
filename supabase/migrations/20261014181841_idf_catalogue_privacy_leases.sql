-- Only IDF-prefixed objects are created. Never run against an unrelated schema automatically.
create schema if not exists extensions;
create extension if not exists vector with schema extensions;
grant usage on schema extensions to authenticated, service_role;

create table public.idf_companies (
  id uuid primary key default gen_random_uuid(),
  name text not null check (length(name) between 2 and 200),
  normalized_name text generated always as (regexp_replace(regexp_replace(lower(name), '\m(limited|ltd|incorporated|inc|corporation|corp|plc|company)\M', '', 'g'), '[^a-z0-9]', '', 'g')) stored unique,
  aliases text[] not null default '{}',
  official_domains text[] not null default '{}',
  identity_evidence jsonb not null default '{}'
);

create table public.idf_reports (
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references public.idf_companies(id),
  company_name text not null,
  report_type text not null check (report_type = 'annual_report'),
  period text not null,
  period_end_year integer not null check (period_end_year between 1900 and 2100),
  language text not null check (language ~ '^[a-z]{2}$'),
  pdf_url text not null check (pdf_url ~ '^https?://'),
  source_page text,
  verified_at timestamptz not null,
  evidence jsonb not null check (jsonb_typeof(evidence) = 'object'),
  sha256 text not null check (sha256 ~ '^[a-f0-9]{64}$'),
  embedding extensions.vector(384),
  unique (company_id, report_type, period, language)
);
create index idf_reports_exact_idx on public.idf_reports (company_id, report_type, period_end_year desc, language);
create index idf_reports_embedding_idx on public.idf_reports using hnsw (embedding extensions.vector_cosine_ops);

create table public.idf_history (
  id uuid primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  query text not null check (length(query) between 1 and 1000),
  status text not null,
  report_id uuid references public.idf_reports(id) on delete set null,
  created_at timestamptz not null default now()
);
create index idf_history_owner_idx on public.idf_history (user_id, created_at desc);
create index idf_history_report_idx on public.idf_history (report_id);

create table public.idf_saved (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  report_id uuid not null references public.idf_reports(id) on delete cascade,
  created_at timestamptz not null default now(),
  unique (user_id, report_id)
);
create index idf_saved_owner_idx on public.idf_saved (user_id, created_at desc);
create index idf_saved_report_idx on public.idf_saved (report_id);

create table public.idf_search_leases (
  key text primary key check (key ~ '^[a-f0-9]{64}$'),
  owner uuid not null,
  expires_at timestamptz not null
);
create index idf_search_leases_expiry_idx on public.idf_search_leases (expires_at);

alter table public.idf_companies enable row level security;
alter table public.idf_reports enable row level security;
alter table public.idf_history enable row level security;
alter table public.idf_saved enable row level security;
alter table public.idf_search_leases enable row level security;

-- Shared official-document metadata is intentionally readable by every signed-in account.
create policy idf_companies_shared_read on public.idf_companies for select to authenticated using (true);
create policy idf_reports_shared_read on public.idf_reports for select to authenticated using (true);
create policy idf_history_owner_select on public.idf_history for select to authenticated using ((select auth.uid()) = user_id);
create policy idf_history_owner_insert on public.idf_history for insert to authenticated with check ((select auth.uid()) = user_id);
create policy idf_history_owner_update on public.idf_history for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy idf_history_owner_delete on public.idf_history for delete to authenticated using ((select auth.uid()) = user_id);
create policy idf_saved_owner_select on public.idf_saved for select to authenticated using ((select auth.uid()) = user_id);
create policy idf_saved_owner_insert on public.idf_saved for insert to authenticated with check ((select auth.uid()) = user_id);
create policy idf_saved_owner_update on public.idf_saved for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy idf_saved_owner_delete on public.idf_saved for delete to authenticated using ((select auth.uid()) = user_id);

revoke all on public.idf_companies, public.idf_reports, public.idf_history, public.idf_saved, public.idf_search_leases from anon, authenticated;
grant select on public.idf_companies, public.idf_reports to authenticated;
grant select, insert, update, delete on public.idf_history, public.idf_saved to authenticated;
grant all on public.idf_companies, public.idf_reports, public.idf_history, public.idf_saved, public.idf_search_leases to service_role;

create function public.idf_resolve_company(search_name text)
returns setof public.idf_companies language sql stable security invoker set search_path = '' as $$
  select c.* from public.idf_companies c
  where c.normalized_name = search_name or exists (
    select 1 from unnest(c.aliases) a
    where regexp_replace(regexp_replace(lower(a), '\m(limited|ltd|incorporated|inc|corporation|corp|plc|company)\M', '', 'g'), '[^a-z0-9]', '', 'g') = search_name
  ) limit 10;
$$;

create function public.idf_upsert_company(company jsonb)
returns setof public.idf_companies language sql security invoker set search_path = '' as $$
  insert into public.idf_companies (id, name, aliases, official_domains, identity_evidence)
  values ((company->>'id')::uuid, company->>'name',
    array(select jsonb_array_elements_text(company->'aliases')),
    array(select jsonb_array_elements_text(company->'official_domains')), company->'identity_evidence')
  on conflict (normalized_name) do update set aliases = excluded.aliases,
    official_domains = excluded.official_domains, identity_evidence = excluded.identity_evidence
  returning *;
$$;

create function public.idf_upsert_report(report jsonb)
returns setof public.idf_reports language sql security invoker set search_path = '' as $$
  insert into public.idf_reports (id, company_id, company_name, report_type, period, period_end_year,
    language, pdf_url, source_page, verified_at, evidence, sha256, embedding)
  values ((report->>'id')::uuid, (report->>'company_id')::uuid, report->>'company_name',
    report->>'report_type', report->>'period', (report->>'period_end_year')::integer,
    report->>'language', report->>'pdf_url', report->>'source_page', (report->>'verified_at')::timestamptz,
    report->'evidence', report->>'sha256', (report->>'embedding')::extensions.vector)
  on conflict (company_id, report_type, period, language) do update set
    pdf_url = excluded.pdf_url, source_page = excluded.source_page, verified_at = excluded.verified_at,
    evidence = excluded.evidence, sha256 = excluded.sha256, embedding = excluded.embedding
  returning *;
$$;

create function public.idf_match_reports(query_embedding extensions.vector(384), match_company_id uuid,
  match_report_type text, match_end_year integer, match_language text, match_count integer default 5)
returns setof public.idf_reports language sql stable security invoker set search_path = '' as $$
  select r.* from public.idf_reports r
  where r.company_id = match_company_id and r.report_type = match_report_type
    and (match_end_year is null or r.period_end_year = match_end_year)
    and r.language = match_language and r.embedding is not null
  order by r.embedding operator(extensions.<=>) query_embedding
  limit least(greatest(match_count, 1), 20);
$$;

create function public.idf_acquire_search_lease(lease_key text, lease_owner uuid, ttl_seconds integer default 210)
returns boolean language plpgsql security invoker set search_path = '' as $$
declare acquired boolean;
begin
  delete from public.idf_search_leases where expires_at < now();
  insert into public.idf_search_leases (key, owner, expires_at)
  values (lease_key, lease_owner, now() + make_interval(secs => least(greatest(ttl_seconds, 30), 900)))
  on conflict (key) do update set owner = excluded.owner, expires_at = excluded.expires_at
    where public.idf_search_leases.expires_at < now()
  returning true into acquired;
  return coalesce(acquired, false);
end;
$$;

create function public.idf_release_search_lease(lease_key text, lease_owner uuid)
returns void language sql security invoker set search_path = '' as $$
  delete from public.idf_search_leases where key = lease_key and owner = lease_owner;
$$;

revoke all on function public.idf_resolve_company(text), public.idf_upsert_company(jsonb),
  public.idf_upsert_report(jsonb), public.idf_match_reports(extensions.vector, uuid, text, integer, text, integer),
  public.idf_acquire_search_lease(text, uuid, integer), public.idf_release_search_lease(text, uuid)
  from public, anon, authenticated;
grant execute on function public.idf_resolve_company(text),
  public.idf_match_reports(extensions.vector, uuid, text, integer, text, integer) to authenticated, service_role;
grant execute on function public.idf_upsert_company(jsonb), public.idf_upsert_report(jsonb),
  public.idf_acquire_search_lease(text, uuid, integer), public.idf_release_search_lease(text, uuid) to service_role;
