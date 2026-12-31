-- Refuse rollback if it would orphan an identity. Preserve data and roll back the app instead.
begin;
lock table public.idf_history, public.idf_saved, public.idf_report_issues, idf_private.owners in access exclusive mode;
do $$ begin
  if exists (select from idf_private.owners where legacy is null) then
    raise exception 'Clerk owners exist. Retain schema and use application rollback.';
  end if;
end $$;
alter policy idf_history_owner_select on public.idf_history using ((select auth.uid()) = user_id);
alter policy idf_history_owner_insert on public.idf_history with check ((select auth.uid()) = user_id);
alter policy idf_history_owner_update on public.idf_history using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
alter policy idf_history_owner_delete on public.idf_history using ((select auth.uid()) = user_id);
alter policy idf_saved_owner_select on public.idf_saved using ((select auth.uid()) = user_id);
alter policy idf_saved_owner_insert on public.idf_saved with check ((select auth.uid()) = user_id);
alter policy idf_saved_owner_update on public.idf_saved using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
alter policy idf_saved_owner_delete on public.idf_saved using ((select auth.uid()) = user_id);
alter policy idf_issues_own_read on public.idf_report_issues using ((select auth.uid()) = user_id);
-- Preserve all review, deduplication and rate-limit logic. Abort on schema drift.
do $migration$
declare fn regprocedure; body text;
begin
  foreach fn in array array['idf_private.submit_issue(uuid,text,text)'::regprocedure,
                            'idf_private.submit_issue_once(uuid,text,text)'::regprocedure] loop
    body := pg_get_functiondef(fn);
    if strpos(body,'caller uuid := idf_private.owner_id();') = 0 then
      raise exception 'Unexpected feedback function';
    end if;
    execute replace(body,'caller uuid := idf_private.owner_id();','caller uuid := auth.uid();');
  end loop;
end $migration$;
drop trigger register_owner on public.idf_history;
alter table public.idf_history drop constraint idf_history_user_id_fkey,
  add foreign key(user_id) references auth.users(id) on delete cascade;
drop trigger register_owner on public.idf_saved;
alter table public.idf_saved drop constraint idf_saved_user_id_fkey,
  add foreign key(user_id) references auth.users(id) on delete cascade;
drop trigger register_owner on public.idf_report_issues;
alter table public.idf_report_issues drop constraint idf_report_issues_user_id_fkey,
  add foreign key(user_id) references auth.users(id) on delete cascade;
drop function public.idf_current_owner();
drop function idf_private.ensure_owner(), idf_private.owner_id(), idf_private.register_legacy();
drop function idf_private.resolve_owner(boolean);
drop table idf_private.owners, idf_private.clerk_config;
commit;
