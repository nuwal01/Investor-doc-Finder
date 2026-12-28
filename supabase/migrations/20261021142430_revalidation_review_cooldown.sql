-- Completed reviews deduplicate complaints for 24 hours, not forever.
alter function idf_private.submit_issue(uuid,text,text) rename to submit_issue_once;
revoke all on function idf_private.submit_issue_once(uuid,text,text) from public, anon, authenticated;

create function idf_private.submit_issue(target_report uuid, issue_category text, issue_comment text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare caller uuid := auth.uid();
begin
  if caller is null then raise exception 'Authentication required' using errcode='42501'; end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(caller::text, 0));
  with restarted as (
    update public.idf_revalidation_jobs j set status='queued',attempts=0,available_at=now(),
      lease_owner=null,lease_expires_at=null,updated_at=now(),detail=null
    from public.idf_reports r
    where r.id=target_report and j.report_id=r.id
      and j.fingerprint=r.sha256 || ':' || coalesce(r.evidence->>'verification_version','legacy') || ':idf-evidence-v1'
      and j.status not in ('queued','processing') and j.updated_at < now()-interval '24 hours'
    returning j.id
  )
  update public.idf_report_issues set review_status='queued' where job_id in (select id from restarted);
  return idf_private.submit_issue_once(target_report,issue_category,issue_comment);
end $$;
revoke all on function idf_private.submit_issue(uuid,text,text) from public, anon;
grant execute on function idf_private.submit_issue(uuid,text,text) to authenticated;
