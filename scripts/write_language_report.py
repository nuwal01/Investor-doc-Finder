"""Document recorded browser results; never makes provider calls or seeds answers."""
import json
from pathlib import Path

ROOT = Path('.local')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def cell(value):
    return str(value or '—').replace('|', '/').replace('\n', ' ').strip()


def main():
    cases = read(ROOT / 'language-eval-queries.json')['cases']
    runs = read(ROOT / 'language-final-runs.json')
    assert len(cases) == 18 and len(runs) == 36 and all(run['code'] == 0 for run in runs)
    baseline = {}
    for suite in ['unfamiliar-v9', 'unfamiliar-v9-final-resume', 'existing-v9', 'microsoft-v9-cover']:
        for row in read(ROOT / f'{suite}-browser-cold.json')['outcomes']:
            baseline[row['query']] = row
    rows = []
    usage = {mode: dict(exa=0, groq=0, embedding=0) for mode in ['cold', 'warm']}
    for index, case in enumerate(cases):
        row = {'query': case['query']}
        for mode in ['cold', 'warm']:
            suite = f'language-final-{index:02}'
            browser = read(ROOT / f'{suite}-browser-{mode}.json')
            outcome = browser['outcomes'][0]
            task = read(ROOT / f'{suite}-{mode}-{index}.json')
            assert not outcome['errors'], (index, mode, outcome['errors'])
            if task.get('report'):
                assert outcome['transport_matches'], (index, mode)
                assert task['cache_hit'] == (mode == 'warm')
            if mode == 'cold':
                assert task['bypass_report_cache'] and not task['cache_hit']
            if task.get('recent_outcome_hit'):
                assert not task['report'] and not task['cache_hit']
                assert all(n == 0 for n in task['provider_usage'].values())
            for provider, count in task['provider_usage'].items():
                usage[mode][provider] += count
            row[mode] = task
            row[mode + '_browser'] = outcome
        if row['cold']['report'] and row['warm']['report']:
            assert row['cold']['report']['sha256'] == row['warm']['report']['sha256'], index
        rows.append(row)
    downloaded = read(ROOT / 'language-downloaded-content.json')
    successes = [row for row in rows if row['cold']['report']]
    assert len(downloaded) == len(successes)
    improved = [row['query'] for row in successes if baseline[row['query']]['status'] != 'completed']
    regressions = [row['query'] for row in rows if baseline[row['query']]['status'] == 'completed' and not row['cold']['report']]
    lines = [
        '<!-- language-2026-10-19-start -->',
        '## Native-language resolution and bounded retries — 19 October 2026', '',
        f'**{len(successes)}/18 fresh searches verified complete annual reports; all {len(successes)} reused verified reports with caching enabled.** Each successful fresh and cached run checked actual Preview, Open and Download bytes against the verified SHA-256. All successful downloaded PDFs were independently re-read through the content verifier. Unsuccessful requests have no verified PDF and no successful PDF-control claim. The frozen five-case v7 baseline and prior 18-case v9 results below remain unchanged.', '',
        'The existing application and v9 financial-completeness requirements remain in place. No report URLs or expected answers were fed to the application. The browser runner passes only the frozen queries, selects **Search live sources again** for fresh runs, and immediately repeats each query with that option off. Company identity memory is retained; fresh runs explicitly bypass relevant report-cache reuse. The earlier `language-toyota-initial` run established the previously unknown Japanese publisher through discovery, before that identity was remembered.', '',
        '### Diagnosis and changes', '',
        '- Native names reached Exa intact, but the old source proposal filter expected the domain spelling to resemble the company name. A native name on an unrelated Latin domain could therefore produce search hits without an eligible page inspection. Matching search hits can now propose HTML inspection. Inspected `og:site_name` or Organization metadata, same-origin canonical and investor navigation establish publisher identity; a snippet, article mention or PDF filename cannot. Known issuer identifiers are compared and conflicts rejected. Only explicitly published aliases are retained; transliterations are not invented. Publisher metadata is not an independent global issuer registry.',
        '- Toyota now resolves `トヨタ自動車株式会社` through publisher metadata at `global.toyota` and discovers the Japanese securities report through the normal pipeline. Its requested Japanese language is preserved; English embeddings are skipped. The PDF identifies issuer E02144 and FY 1 April 2023–31 March 2024. Actual consolidated balance-sheet content is on physical pages 129–130, income 131, cash flows 134, notes 135 and audit 233. Visual inspection confirmed the numeric balance sheet and PwC Japan audit; the balance sheet shows total assets of 90,114,296 million yen at 31 March 2024.',
        '- Aramco native-name candidates now reach inspection, but official pages timed out in the live run before publisher identity or a PDF could be verified. This is **source unavailable**, not evidence that no report exists. A separate, previously downloaded independent Arabic reference has presentation-form/ligature damage, interleaved columns and fragmented/reversed dates. Alternate text extraction did not repair it. Local Arabic OCR now targets at most ten cover/audit/financial regions within 60 seconds and the existing task deadline. The reference diagnostic recovered audit text but still rejected balance sheet, income and cash-flow content. It selected nine regions on physical pages 1, 80, 84, 85 and 86. Visual financial tables exist; reliable automated title/column-year/figure extraction remains unresolved. This diagnostic PDF was never seeded into discovery or certified in the catalogue.',
        '- Arabic annual-caption/fiscal-date parsing and literal in-PDF legal-name definitions now preserve company/period evidence. These do not bypass issuer, report-type, language, audit, numeric statement content, notes or completeness checks. Standalone sustainability reports still fail; complete annual reports may contain sustainability sections.',
        '- Unresolved outcomes are reused for 120 seconds by default, keyed by company, period, language and statement scope, with at most 256 process-local entries. The UI explains the retry window. Reuse has `recent_outcome_hit=true`, `cache_hit=false`, no report and zero provider calls. Explicit fresh search bypasses this policy. Unit tests cover expiry, fresh bypass, key separation and deadline failures. No private account data or PDF is held in this retry cache.', '',
        '### Stage-by-stage live results', '',
        '| Query | Discovery / fetching | Financial verification | Immediate repeat | PDF controls, fresh / repeat | Exa fresh / repeat |',
        '|---|---|---|---|---|---|',
    ]
    for row in rows:
        cold, warm = row['cold'], row['warm']
        ok = bool(cold['report'])
        stage = 'Resolved; PDF fetched' if ok else ('Candidates; sources unavailable' if cold['status'] == 'source_unavailable' else cold['status'])
        repeat = 'Verified cache reuse' if warm['cache_hit'] else 'Recent unresolved outcome; zero calls' if warm.get('recent_outcome_hit') else warm['status']
        lines.append(f"| {cell(row['query'])} | {stage} | {'Complete; ' + cold['report']['evidence']['financial_statement_scope'] if ok else 'Rejected / incomplete' if cold.get('verification_outcomes') else 'Not reached'} | {repeat} | {'3/3 match / 3/3 match' if ok and warm['report'] else 'Unavailable / unavailable'} | {cold['provider_usage']['exa']} / {warm['provider_usage']['exa']} |")
    lines += ['', '### Discovered documents and interpreted periods', '',
        'A dash means no PDF was verified, not that no report exists. Titles below come from PDF evidence, not the requested document type. Long cover disclaimers are shortened to the detected annual-report title phrase; full cover text remains in the evidence. Full traces contain every proposed URL and rejection.', '',
        '| Query | Discovered verified PDF | Detected title / type | Actual period | Fresh / cached result |',
        '|---|---|---|---|---|']
    for row in rows:
        report = row['cold']['report']
        ev = report['evidence'] if report else {}
        title_text = ev.get('detected_document_title', '')
        if len(title_text) > 200:
            title_text = ev.get('document_title_evidence') or title_text
        title = f"{title_text} ({ev.get('detected_document_type', '')})" if report else '—'
        period = f"{report['period']}; {ev.get('reporting_period_description', '')}" if report else 'Unverified'
        result = 'Verified / verified cache' if report else f"{row['cold']['status']} / {row['warm']['status']}"
        lines.append(f"| {cell(row['query'])} | {report['pdf_url'] if report else '—'} | {cell(title)} | {cell(period)} | {result} |")
    lines += ['', '### Failures, comparison and provider accounting', '',
        f"Compared with the prior v9 baseline: improved = {', '.join(improved) or 'none'}; previously passing cases now failing = {', '.join(regressions) or 'none'}. This is a small frozen sample, not universal coverage.", '']
    for row in rows:
        if any(name in row['query'] for name in ['Diageo', 'Sage', 'NEXT']):
            outcome = 'now fetched and passed complete financial verification' if row['cold']['report'] else 'still unresolved; detailed source failures follow'
            lines.append(f"- {row['query']}: prior v9 status `{baseline[row['query']]['status']}`; {outcome}. Prior Diageo/NEXT traces recorded connection limits; Sage recorded HTTP 403 and connection limits. These are source-access observations, not proof that the reports are absent or that the financial-layout verifier regressed. The current English financial checks were not relaxed. No restriction was bypassed.")
    lines.append('')
    for row in rows:
        if row['cold']['report']:
            continue
        task = row['cold']
        failures = [a for a in task['completed_actions'] if a.get('status') in {'source_unavailable', 'rejected', 'running'}]
        lines += [f"**{row['query']}** — {task['message']}", '']
        for action in failures:
            reason = 'Interrupted at the task deadline' if action['status'] == 'running' else action.get('reason') or action['status']
            lines.append(f"- `{action['kind']}` {action['argument']}: {reason}." )
        for outcome in task.get('verification_outcomes', []):
            lines.append(f"- PDF verification {outcome.get('url')}: {outcome.get('reason', outcome.get('verified'))}.")
        lines.append('')
    lines += [
        f"Final 36 browser requests: fresh provider usage **{usage['cold']}**; immediate-repeat usage **{usage['warm']}**. Counts are recorded application provider invocations; source-page/PDF HTTP requests and local OCR are separate. Earlier targeted live attempts added Toyota Exa 1 and Aramco Exa 3 (both embedding/Groq 0), preserved separately; they are not hidden inside the final matrix. Independent local PDF re-reading and OCR made no provider calls.", '',
        'Validation: full Python suite **203 passed, 4 skipped**, including the opt-in Chromium broker regression; three subsequently added OCR-bound/missing-runtime/Arabic-period tests **3 passed**. Thus 206 passing tests were exercised across those runs. Browser UI fixtures **18 passed**; TypeScript and Ruff passed. Fixture tests do not prove live provider availability. There was no production build. The existing v9 quarantine and protected-delivery requirements remain active; this update does not delete unrelated catalogue rows, history, accounts or saved relationships.', '',
        'Evidence: `.local/language-final-runs.json`, `.local/language-final-NN-{cold,warm}-N.json` (full interpreted request, Exa queries/hits, actions, fetch failures and verification outcomes), `.local/language-final-NN-browser-{cold,warm}.json` (actual browser control hashes), `.local/language-downloaded-content.json` (re-read section pages), and `.local/arabic-final-diagnosis.json` (independent OCR failure). Browser screenshots and downloaded PDFs are retained beside these files. Runtime prerequisites and untested Linux/Render limits are in [RENDER.md](RENDER.md#optional-local-arabic-text-recovery).', '',
        'Remaining limits: Arabic financial extraction remains unreliable for the Aramco reference; inaccessible sources cannot be certified; publisher claims/limited filing authorities are not a global identity registry; language/title/financial-layout rules cover only tested conventions; English-only embeddings are deliberately skipped for native/non-English requests. No requested language is silently replaced. Negative retry entries are process-local and do not coordinate across multiple API workers. Both services are kept local; no push or deployment.', '',
        '<!-- language-2026-10-19-end -->', '',
    ]
    path = Path('docs/VERIFICATION.md')
    original = path.read_text(encoding='utf-8')
    start, end = '<!-- language-2026-10-19-start -->', '<!-- language-2026-10-19-end -->'
    if start in original:
        before, rest = original.split(start, 1)
        _, after = rest.split(end, 1)
        original = before + after.lstrip('\n')
    original = original.replace('Updated 18 October 2026 (Asia/Calcutta).', 'Updated 19 October 2026 (Asia/Calcutta).', 1)
    marker = '<!-- unfamiliar-v9-start -->'
    path.write_text(original.replace(marker, '\n'.join(lines) + marker, 1), encoding='utf-8')
    summary = {'successes': len(successes), 'improved': improved, 'regressions': regressions, 'provider_usage': usage}
    (ROOT / 'language-final-summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    todo = Path('TODO.md')
    text = todo.read_text(encoding='utf-8')
    marker_start = '<!-- language-followup-start -->'
    marker_end = '<!-- language-followup-end -->'
    if marker_start in text:
        before, rest = text.split(marker_start, 1)
        _, after = rest.split(marker_end, 1)
        text = before + after.lstrip('\n')
    unresolved = ', '.join(row['query'] for row in rows if not row['cold']['report'])
    update = f'''{marker_start}
## Native-language and retry follow-up — 19 October 2026

- [x] Trace native names from parsing through Exa and source eligibility; inspect publisher identity independently of English/domain spelling.
- [x] Retain explicit published aliases and issuer identifiers; reject conflicting identifiers and unrelated publisher mentions.
- [x] Discover Toyota's Japanese report through the normal pipeline, preserve Japanese, and verify its complete consolidated financial content.
- [x] Diagnose the Arabic reference's damaged text and implement bounded local cover/audit/financial OCR; reject unresolved financial content.
- [x] Implement short-lived unresolved-outcome reuse with explicit fresh bypass, expiry, language/period/scope isolation and zero repeat provider calls.
- [x] Retest all 18 frozen queries through the actual browser: {len(successes)} verified fresh results, each with verified cache reuse and matching Preview/Open/Download bytes. Re-read every successful PDF.
- [x] Preserve original baselines and record provider counts, changed outcomes, source failures and limitations in [VERIFICATION.md](docs/VERIFICATION.md).
- [x] Exercise 206 Python tests across the full suite and new targeted checks, 18 UI tests, TypeScript and Ruff; document Windows/Chromium and optional Arabic OCR prerequisites.
- [ ] Resolve remaining cases conservatively: {unresolved or 'none in this small evaluation; broader coverage remains unproven'}.
- [ ] Validate optional Arabic OCR and Chromium isolation under a future Linux/Render runtime before any deployment; no deployment performed.

{marker_end}

'''
    header, rest = text.split('\n', 1)
    todo.write_text(header + '\n\n' + update + rest.lstrip('\n'), encoding='utf-8')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
