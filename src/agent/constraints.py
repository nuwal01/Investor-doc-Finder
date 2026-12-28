"""Merge explicit filters without silently replacing natural-language constraints."""
import re

from src.agent.parsing import LANGUAGES
from src.agent.state import ReportRequest


def merge_constraints(query, request, filters):
    data = request.model_dump()
    conflicts = []
    explicit_language = any(re.search(r'\b' + re.escape(word) + r'\b', query, re.I) for word in LANGUAGES)
    explicit_language = explicit_language or any(term in query.casefold() for term in ['faaliyet raporu', 'التقرير السنوي', '有価証券報告書'])
    supplied = filters.model_dump(exclude_none=True)
    for field, value in supplied.items():
        prior = data.get(field)
        explicit = field == 'country' and prior is not None
        if field == 'language':
            explicit = explicit_language
        elif field.startswith('period_'):
            explicit = prior is not None or request.latest
        elif field == 'financial_scope':
            explicit = bool(re.search(r'\b(consolidated|standalone|separate)\b', query, re.I))
        if explicit and prior != value:
            conflicts.append(f"{field.replace('_', ' ')}: request says {prior or 'latest'}, filter says {value}")
        data[field] = value
    if filters.period_end_year is not None:
        data['latest'] = False
    # A year-only filter can coexist with an explicit matching fiscal range.
    if conflicts:
        return request, conflicts
    return ReportRequest.model_validate(data), []


def report_matches_constraints(report, request):
    evidence = report.evidence
    if report.language != request.language:
        return False
    if request.period_end_year is not None and report.period_end_year != request.period_end_year:
        return False
    if request.period_start_year is not None and evidence.get('period_start_year') != request.period_start_year:
        return False
    if request.financial_scope != 'prefer_consolidated' and evidence.get('financial_statement_scope') != request.financial_scope:
        return False
    if request.country and evidence.get('issuer_jurisdiction', {}).get('country') != request.country:
        return False
    return True
