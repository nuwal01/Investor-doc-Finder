-- Semantic company matches are suggestions, never authoritative identity decisions.
create function public.idf_suggest_companies(query_embedding extensions.vector(384), match_end_year integer,
  match_language text, match_count integer default 5)
returns setof public.idf_companies language sql stable security invoker set search_path = '' as $$
  select c.* from public.idf_companies c
  join (
    select r.company_id, min(r.embedding operator(extensions.<=>) query_embedding) as distance
    from public.idf_reports r
    where r.report_type = 'annual_report' and r.embedding is not null
      and (match_end_year is null or r.period_end_year = match_end_year)
      and r.language = match_language
    group by r.company_id
  ) suggestions on suggestions.company_id = c.id
  where suggestions.distance <= 0.35
  order by suggestions.distance
  limit least(greatest(match_count, 1), 5);
$$;
revoke all on function public.idf_suggest_companies(extensions.vector, integer, text, integer)
  from public, anon, authenticated;
grant execute on function public.idf_suggest_companies(extensions.vector, integer, text, integer)
  to authenticated, service_role;
