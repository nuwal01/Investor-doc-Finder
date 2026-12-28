-- Private feedback and bounded durable work. No catalogue mutation from a complaint.
create schema if not exists idf_private;
revoke all on schema idf_private from public, anon;
grant usage on schema idf_private to authenticated, service_role;

create table public.idf_revalidation_jobs (
  id uuid primary key default gen_random_uuid(),
  report_id uuid not null references public.idf_reports(id),
  fingerprint text not null,
  status text not null default 'queued' check (status in
    ('queued','processing','verified','corrected','quarantined','source_unavailable','needs_review')),
  attempts integer not null default 0 check (attempts between 0 and 3),
  available_at timestamptz not null default now(),
  lease_owner uuid,
  lease_expires_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  detail text check (length(detail) <= 1000),
  unique(report_id, fingerprint)
);
create index idf_revalidation_pending on public.idf_revalidation_jobs(available_at)
  where status in ('queued','processing');
alter table public.idf_revalidation_jobs enable row level security;
revoke all on public.idf_revalidation_jobs from public, anon, authenticated;
grant all on public.idf_revalidation_jobs to service_role;

create table public.idf_report_issues (
  id uuid primary key default gen_random_uuid(),
  report_id uuid not null references public.idf_reports(id),
  user_id uuid not null references auth.users(id) on delete cascade,
  job_id uuid not null references public.idf_revalidation_jobs(id),
  category text not null check (category in ('wrong_company','wrong_period','wrong_type',
    'incomplete_financials','wrong_language_or_basis','broken_pdf')),
  comment text not null default '' check (length(comment) <= 2000),
  created_at timestamptz not null default now(),
  review_status text not null default 'queued' check (review_status in
    ('queued','processing','verified','corrected','quarantined','source_unavailable','needs_review')),
  unique(user_id, job_id, category)
);
create index idf_report_issues_owner on public.idf_report_issues(user_id, report_id);
create index idf_report_issues_job on public.idf_report_issues(job_id);
alter table public.idf_report_issues enable row level security;
revoke all on public.idf_report_issues from public, anon, authenticated;
grant select on public.idf_report_issues to authenticated;
grant all on public.idf_report_issues to service_role;
create policy idf_issues_own_read on public.idf_report_issues for select to authenticated
  using ((select auth.uid()) = user_id);

-- The definer is private, validates the real caller, and only inserts feedback/work.
-- The public RPC is an invoker wrapper; no client can change decisions or jobs.
create function idf_private.submit_issue(target_report uuid, issue_category text, issue_comment text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
  caller uuid := auth.uid();
  report_row public.idf_reports;
  job_row public.idf_revalidation_jobs;
  issue_row public.idf_report_issues;
  already_exists boolean := false;
begin
  if caller is null then raise exception 'Authentication required' using errcode = '42501'; end if;
  if issue_category is null or issue_category not in ('wrong_company','wrong_period','wrong_type',
     'incomplete_financials','wrong_language_or_basis','broken_pdf')
     or issue_comment is null or length(issue_comment) > 2000 then
    raise exception 'Invalid issue' using errcode = '22023';
  end if;
  -- Serialize one user's submissions, bounding even callers who bypass the API.
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(caller::text, 0));
  select * into report_row from public.idf_reports where id = target_report;
  if not found then raise exception 'Report not found' using errcode = '22023'; end if;
  if (select count(*) from public.idf_report_issues where user_id=caller
      and created_at > now() - interval '1 day') >= 20 then
    raise exception 'Daily feedback limit reached' using errcode = '54000';
  end if;
  insert into public.idf_revalidation_jobs(report_id,fingerprint)
    values (target_report, report_row.sha256 || ':' ||
      coalesce(report_row.evidence->>'verification_version','legacy') || ':idf-evidence-v1')
    on conflict (report_id,fingerprint) do nothing;
  select * into job_row from public.idf_revalidation_jobs where report_id=target_report
    and fingerprint=report_row.sha256 || ':' ||
      coalesce(report_row.evidence->>'verification_version','legacy') || ':idf-evidence-v1';
  insert into public.idf_report_issues(report_id,user_id,job_id,category,comment,review_status)
    values(target_report,caller,job_row.id,issue_category,trim(issue_comment),job_row.status)
    on conflict (user_id,job_id,category) do nothing returning * into issue_row;
  if not found then
    already_exists := true;
    select * into issue_row from public.idf_report_issues
      where user_id=caller and job_id=job_row.id and category=issue_category;
  end if;
  return (to_jsonb(issue_row) - 'user_id' - 'job_id') ||
    jsonb_build_object('duplicate',already_exists);
end $$;
revoke all on function idf_private.submit_issue(uuid,text,text) from public, anon;
grant execute on function idf_private.submit_issue(uuid,text,text) to authenticated;
create function public.idf_submit_report_issue(target_report uuid, issue_category text, issue_comment text default '')
returns jsonb language sql security invoker set search_path = '' as $$
  select idf_private.submit_issue(target_report,issue_category,issue_comment)
$$;
revoke all on function public.idf_submit_report_issue(uuid,text,text) from public, anon;
grant execute on function public.idf_submit_report_issue(uuid,text,text) to authenticated;

create function public.idf_claim_revalidation(worker uuid)
returns setof public.idf_revalidation_jobs language plpgsql security invoker set search_path = '' as $$
declare claimed public.idf_revalidation_jobs;
begin
  -- Expired final attempts remain visible for manual review instead of looping.
  with exhausted as (
    update public.idf_revalidation_jobs set status='needs_review',updated_at=now(),
      detail='Worker lease expired after the final bounded attempt'
    where status='processing' and lease_expires_at < now() and attempts >= 3 returning id
  )
  update public.idf_report_issues set review_status='needs_review' where job_id in (select id from exhausted);
  select * into claimed from public.idf_revalidation_jobs
    where attempts < 3 and ((status='queued' and available_at <= now()) or
      (status='processing' and lease_expires_at < now()))
    order by available_at,id for update skip locked limit 1;
  if not found then return; end if;
  update public.idf_revalidation_jobs set status='processing',attempts=attempts+1,
    lease_owner=worker,lease_expires_at=now()+interval '5 minutes',updated_at=now()
    where id=claimed.id returning * into claimed;
  update public.idf_report_issues set review_status='processing' where job_id=claimed.id;
  return next claimed;
end $$;
revoke all on function public.idf_claim_revalidation(uuid) from public, anon, authenticated;
grant execute on function public.idf_claim_revalidation(uuid) to service_role;

create function public.idf_finish_revalidation(job uuid, worker uuid, outcome text, explanation text default '')
returns boolean language plpgsql security invoker set search_path = '' as $$
declare finished public.idf_revalidation_jobs;
begin
  if outcome not in ('queued','verified','corrected','quarantined','source_unavailable','needs_review')
      or length(explanation)>1000 then raise exception 'Invalid outcome'; end if;
  update public.idf_revalidation_jobs set
    status=case when outcome='queued' and attempts>=3 then 'source_unavailable' else outcome end,
    detail=explanation, available_at=now()+interval '2 minutes',
    lease_owner=null,lease_expires_at=null,updated_at=now()
    where id=job and lease_owner=worker and status='processing' and lease_expires_at>now()
    returning * into finished;
  if not found then return false; end if;
  update public.idf_report_issues set review_status=finished.status where job_id=job;
  return true;
end $$;
revoke all on function public.idf_finish_revalidation(uuid,uuid,text,text) from public, anon, authenticated;
grant execute on function public.idf_finish_revalidation(uuid,uuid,text,text) to service_role;
