"""Summarize recorded tasks only; never call providers or infer passing outcomes."""
import json
from pathlib import Path
from collections import Counter
from statistics import median


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def task_summary(record):
    task = record['task']
    events = task.get('diagnostics', [])
    stages = {}
    for event in events:
        row = stages.setdefault(event['stage'], {'count': 0, 'elapsed_ms': 0})
        row['count'] += 1
        row['elapsed_ms'] = round(row['elapsed_ms'] + event['elapsed_ms'], 2)
    if task.get('diagnostics_complete'):
        stages = task['stage_summary']
    attempts = [e for e in events if e['stage'] == 'http_attempt']
    if not attempts:
        attempts = [e for e in events if e['stage'] == 'http_response']
    return {'id': task['id'], 'query': task['query'], 'mode': record['mode'],
        'elapsed_ms': record['elapsed_ms'], 'task_elapsed_ms': task.get('elapsed_ms'),
        'diagnostics_ready_ms': record.get('diagnostics_ready_ms'),
        'submit_ms': record['submit_ms'], 'status': task['status'], 'cache_hit': task['cache_hit'],
        'recent_outcome_hit': task['recent_outcome_hit'], 'provider_usage': task['provider_usage'],
        'interpreted_request': task['interpreted_request'], 'stages': stages,
        'http_status_counts': dict(Counter(str(e.get('status')) for e in attempts)),
        'reason_counts': dict(Counter(e.get('reason_code', 'unknown') for e in task['completed_actions']
            if e.get('reason_code'))), 'retry_count': sum(bool(e.get('retry_scheduled')) for e in task['completed_actions']),
        'message': task['message'], 'pdf_url': (task.get('report') or {}).get('pdf_url')}


def main():
    root = Path('.local')
    cases = []
    for index in range(9):
        phases = {}
        for phase in ['before', 'after', 'final']:
            prefix = 'idf22-before-rest' if phase == 'before' and index >= 4 else f'idf22-{phase}'
            rows = []
            for mode in ['fresh_first', 'immediate_retry', 'subsequent_cache', 'fresh_repeat']:
                path = root / f'{prefix}-{index}-{mode}.json'
                if path.exists():
                    rows.append(task_summary(read(path)))
            fresh = [row['elapsed_ms'] for row in rows if row['mode'].startswith('fresh')]
            phases[phase] = {'runs': rows, 'fresh_n': len(fresh),
                             'fresh_median_ms': median(fresh) if fresh else None}
        cases.append({'index': index, **phases})
    # Deduplicate all captured attempts, including interrupted/restarted matrix artifacts.
    unique = {}
    for path in root.glob('idf22-*.json'):
        record = read(path)
        if isinstance(record, dict) and isinstance(record.get('task'), dict):
            unique[record['task']['id']] = task_summary(record)
        elif isinstance(record, dict) and record.get('id') and record.get('provider_usage'):
            unique.setdefault(record['id'], {'provider_usage': record['provider_usage']})
    usage = Counter()
    for row in unique.values():
        usage.update(row['provider_usage'])
    output = {'cases': cases, 'recorded_task_count': len(unique), 'provider_usage': dict(usage),
              'notes': ['Nested stage durations must not be added as total latency.',
                        'Per-company fresh n=2 when complete; p95 is not estimated from two samples.',
                        'Fresh bypasses relevant report memory; existing company identity is retained.']}
    (root / 'idf22-measurements.json').write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'tasks': len(unique), 'usage': dict(usage)}))
    for case in cases:
        print(json.dumps({'case': case['index'], 'before_ms': case['before']['fresh_median_ms'],
                          'after_ms': case['after']['fresh_median_ms'],
                          'final_ms': case['final']['fresh_median_ms'],
                          'after': [(r['mode'], r['status'], r['elapsed_ms']) for r in case['after']['runs']]}))


if __name__ == '__main__':
    main()
