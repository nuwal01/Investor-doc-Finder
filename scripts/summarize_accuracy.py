"""Validate and summarize live browser artifacts; never modify catalogue/search data."""
import json
from pathlib import Path

from src.tools.document_identity import VERIFICATION_VERSION

summary = {'verification_version': VERIFICATION_VERSION, 'suites': {}}
for suite in ('accuracy', 'additional', 'unseen', 'holdout'):
    cold = json.loads(Path(f'.local/{suite}-browser-cold.json').read_text(encoding='utf-8'))
    warm = json.loads(Path(f'.local/{suite}-browser-warm.json').read_text(encoding='utf-8'))
    rows = []
    assert len(cold['outcomes']) == (4 if suite == 'accuracy' else 3)
    assert len(warm['outcomes']) == len(cold['outcomes'])
    for index, (fresh, cached) in enumerate(zip(cold['outcomes'], warm['outcomes'], strict=True)):
        assert fresh['query'] == cached['query']
        task = json.loads(Path(f'.local/{suite}-cold-{index}.json').read_text(encoding='utf-8'))
        row = {'query': fresh['query'], 'interpreted_request': task['interpreted_request'],
               'resolved_company': (task.get('company') or {}).get('name'),
               'fresh_status': fresh['status'], 'cached_status': cached['status'],
               'fresh_provider_usage': fresh.get('provider_usage'), 'cached_provider_usage': cached.get('provider_usage'),
               'source_failures': [action for action in task.get('completed_actions', [])
                                   if action['status'] in {'source_unavailable', 'provider_limit'}],
               'verification_outcomes': task.get('verification_outcomes', [])}
        row['message'] = task.get('message')
        row['official_report_pages'] = task.get('official_report_pages', [])
        row['non_pdf_downloads'] = task.get('non_pdf_downloads', [])
        for result in (fresh, cached):
            if result['status'] == 'completed':
                assert result['evidence']['verification_version'] == VERIFICATION_VERSION
                assert result['transport_matches'] and not result['errors']
        if cached['status'] == 'completed':
            assert cached['cache_hit'] and cached['provider_usage']['exa'] == 0
        if fresh['status'] == 'completed':
            assert not fresh['cache_hit'] and fresh['provider_usage']['exa'] >= 1
            assert cached['status'] == 'completed'
            assert fresh['download']['sha256'] == cached['download']['sha256']
        else:
            assert suite != 'accuracy', 'A required case remains unresolved'
            if task.get('non_pdf_downloads'):
                assert task.get('official_report_pages') and not task.get('report')
                assert all(result.get('official_page_links') and not result['errors'] for result in (fresh, cached))
        document = fresh if fresh['status'] == 'completed' else cached
        if document['status'] == 'completed':
            row.update(url=document['url'], title=document['evidence']['detected_document_title'],
                       detected_type=document['evidence']['detected_document_type'], period=document['period'],
                       reporting_period=document['evidence'].get('reporting_period_description'),
                       pages=document['evidence']['page_count'], sha256=document['download']['sha256'],
                       sections=document['evidence']['financial_sections'], all_pdf_controls_match=True)
        rows.append(row)
        print(json.dumps({key: value for key, value in row.items() if key in {
            'query', 'fresh_status', 'cached_status', 'fresh_provider_usage', 'cached_provider_usage', 'all_pdf_controls_match'}}, ensure_ascii=True))
    summary['suites'][suite] = {'results': rows, 'browser_request_errors': {
        'cold': cold['browser_errors'], 'warm': warm['browser_errors']}}
summary['provider_totals'] = {mode: {provider: sum(
    row[f'{mode}_provider_usage'].get(provider, 0) for suite in summary['suites'].values() for row in suite['results'])
    for provider in ('exa', 'groq', 'embedding')} for mode in ('fresh', 'cached')}
archives = sorted(Path('.local').glob('reliability-concurrent-*'))
if archives:
    earlier = []
    for suite in summary['suites']:
        artifact = archives[-1] / f'{suite}-browser-cold.json'
        earlier.extend(json.loads(artifact.read_text(encoding='utf-8'))['outcomes'])
    summary['earlier_concurrent_provider_totals'] = {
        provider: sum(row['provider_usage'].get(provider, 0) for row in earlier)
        for provider in ('exa', 'groq', 'embedding')}
    summary['earlier_concurrent_artifact_directory'] = str(archives[-1])
Path('.local/reliability-final-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
