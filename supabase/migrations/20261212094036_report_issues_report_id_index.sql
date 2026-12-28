-- Support FK checks when a referenced report is deleted or its ID changes.
create index idf_report_issues_report on public.idf_report_issues (report_id);
