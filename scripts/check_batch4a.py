"""Sequential local failure reproductions; retain every full traceback, no live opt-ins."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

CASES = [
    'tests/test_accuracy.py::test_previously_verified_sustainability_cache_is_quarantined_and_search_continues',
    'tests/test_international.py::test_documentless_official_page_gets_one_early_alternate_query',
    'tests/test_reliability.py::test_direct_official_pdf_can_establish_company_after_full_verification',
    'tests/test_reliability.py::test_initial_pdf_name_mismatch_can_retry_after_official_legal_name_resolution',
    'tests/test_tools.py::test_pdf_content_period_ignores_upload_path',
    'tests/test_unfamiliar.py::test_exchange_filing_verified_without_turning_exchange_into_issuer_domain',
]

if __name__ == '__main__':
    output = Path('.local/batch4a-2026-11-13') / sys.argv[1]
    output.mkdir(parents=True, exist_ok=False)
    environment = dict(os.environ, IDF_RUN_LIVE_TESTS='0', IDF_RUN_LIVE_AUTH='0',
                       IDF_BROWSER_RUNTIME_TESTS='1', EXA_API_KEY='', GROQ_API_KEY='',
                       PLAYWRIGHT_BROWSERS_PATH=str(Path('.local/readiness-browsers').resolve()))
    results = []
    extra = []
    if len(sys.argv) > 2 and sys.argv[2] == 'diagnostics':
        extra = ['-p', 'scripts.batch4a_diagnostics']
        environment['IDF_DIAGNOSTIC_OUTPUT'] = str((output / 'timings.jsonl').resolve())
    for index, case in enumerate(CASES, 1):
        start = time.perf_counter()
        with (output / f'{index}.log').open('w', encoding='utf-8') as log:
            try:
                result = subprocess.run([sys.executable, '-m', 'pytest', *extra, case, '-vv', '--tb=long',
                                         '--durations=0', '-o', 'faulthandler_timeout=120'],
                                        env=environment, stdout=log, stderr=subprocess.STDOUT, timeout=180)
                exit_code = result.returncode
            except subprocess.TimeoutExpired:
                log.write('\nDiagnostic runner exceeded its 180-second per-case bound.\n')
                exit_code = 124
        row = dict(test=case, exit_code=exit_code, seconds=time.perf_counter()-start)
        results.append(row)
        (output / 'results.json').write_text(json.dumps(results, indent=2))
        print(json.dumps(row), flush=True)
