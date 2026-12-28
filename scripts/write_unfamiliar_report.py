"""Publish recorded acceptance evidence; never supplies answers to discovery."""
import json
from pathlib import Path

ROOT = Path('.local')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def cell(value):
    return str(value or '—').replace('|', '\\|').replace('\n', ' ')


def outcomes(suite, mode):
    path = ROOT / f'{suite}-browser-{mode}.json'
    return {row['query']: row for row in read(path)['outcomes']} if path.exists() else {}


def result(row):
    if not row:
        return 'Not completed'
    if row['status'] != 'completed':
        return row['status'] + '; no verified PDF'
    controls = 'three PDF controls match' if row.get('transport_matches') else 'PDF controls NOT confirmed'
    return ('cache hit' if row['cache_hit'] else 'live verified') + '; ' + controls


lines = ['<!-- unfamiliar-v9-start -->', '## Unfamiliar companies and complete financial statements — 18 October 2026', '',
    'Current policy: **idf-pdf-v9**. Historical v7 results below are retained as historical evidence. '
    'This update keeps the existing application and architecture. No report answers were seeded, no application build was run, and nothing was pushed or deployed.', '',
    '### Diagnosis established before changing behavior', '',
    'The original Madhya Bharat request was parsed correctly: Madhya Bharat Agro Products Limited, FY 2023–2024, English. '
    'The first Exa response already returned the genuine NSE PDF as its first candidate. The source-eligibility filter discarded the exchange host and the abbreviated company domain `mbapl.com`. '
    'All three baseline actions were searches: **zero page inspections, zero PDF fetches and zero PDF verification rejections**. The exact original failure was source resolution, not PDF metadata.', '',
    'Baseline Exa queries:', '',
    '1. `"Madhya Bharat Agro Products Limited" 2023-2024 annual report official investor relations`',
    '2. `Madhya Bharat Agro Products annual reports investor financial statements 2023-2024 PDF`',
    '3. `"Madhya Bharat Agro Products Limited" official website investor relations`', '',
    'The old company URL `https://www.mbapl.com/wp-content/uploads/2024/08/MBAPL-Annual-Report-23-24-min.pdf` independently returned HTTP 200, `text/html`, 55,130 bytes, with an HTML signature. '
    'The independently obtained NSE filing returned a real 120-page PDF (3,766,462 bytes), generic metadata title “Microsoft Word - Reg- 34”, a submission letter on physical page 1, and the 27th Annual Report 2023–24 cover on page 2. '
    'The actual standalone audit is on page 71, balance sheet 80, profit and loss 81, cash flows 82 and notes 84; statements end 31 March 2024. '
    'The balance sheet contains actual assets, liabilities and equity figures, including total assets of 80,426.23 lakh. Metadata and the submission letter alone never authorize verification.', '',
    'Baseline candidates and decisions are in `.local/unfamiliar-v7-cold-0.json`. '
    'The independent diagnostic replay in `.local/unfamiliar-independent-baseline.json` records full Exa hit text, reference fetches and signatures. '
    'Its three Exa requests are a later replay, not a claim that provider responses were identical to the initial browser run. '
    'Final task JSON records interpreted requests, exact queries, provider text, source-resolution decisions, completed actions, fetch responses and every verification rejection.', '',
    '### General changes', '',
    '- Preserve Unicode company names, meaningful legal-name words and requested report language; recognize Turkish, Arabic and Japanese annual-report terms and native fiscal dates. Native-language queries remain in the requested language.',
    '- Propose abbreviated domains from legal-name initials, then require issuer and document evidence. Proposals never prove company ownership by themselves.',
    '- Recognize bounded, canonical HTTPS filing routes on NSE, BSE and SEC; distinguish exchange-filed/regulator-filed provenance from company publication. Exchange domains are never saved as company-owned domains. This is a finite authority registry, not worldwide exchange support.',
    '- Treat HTML returned by a stale PDF URL as HTML navigation within the existing budget; never accept the extension or MIME alone. Recognize submission-letter wrappers only when the enclosed report actually passes cover, issuer, period, language and complete-content verification.',
    '- Search deep PDF sections using bounded text allocation. Require actual statement headings, financial rows and numerical values for balance sheet, income/profit and loss and operating/investing/financing cash flows, plus substantive notes and an independent audit opinion for the issuer and period. Contents pages, references and mismatched statement scopes do not qualify.',
    '- Prefer a coherent consolidated set. A verified standalone report triggers at most one additional consolidated search within existing limits, then remains an explicitly labelled fallback. Explicit standalone/consolidated requests are respected.',
    '- Enforce v9 completeness and scope evidence in new discoveries, cached results, UI verification badges and protected PDF delivery. Existing secure-fetch DNS, address, redirect, port, size and Chromium broker protections remain in place.', '',
    'These are content-evidence rules, not an accounting reconciliation or proof that every note is exhaustive. Unsupported layouts fail closed. The minimum report length and finite language patterns can reject legitimate reports.', '',
    '### Frozen independent evaluation', '',
    '`docs/evaluations/unfamiliar-2026-10-17.json` was frozen before production edits. Expected PDFs were established separately from official sources; the browser harness passes only its query strings to IDF. '
    'All five initial v7 fresh searches returned `not_found` (15 Exa calls, zero Groq, five embeddings). '
    'The intermediate v8 iteration used nine Exa calls; it is not final-policy acceptance. Independent diagnostic replay added three Exa calls.', '',
    '| Query | Independently expected PDF (not seeded) | Initial result | Final fresh result | Cache-enabled repeat |',
    '| --- | --- | --- | --- | --- |']

frozen = read('docs/evaluations/unfamiliar-2026-10-17.json')['cases']
cold = outcomes('unfamiliar-v9', 'cold')
cold.update(outcomes('unfamiliar-v9-resume', 'cold'))
cold.update(outcomes('unfamiliar-v9-final-resume', 'cold'))
warm = outcomes('unfamiliar-v9', 'warm')
for case in frozen:
    query = case['query']
    lines.append('| ' + ' | '.join(map(cell, [query, f"[Independent reference]({case['reference']})", 'not_found', result(cold.get(query)), result(warm.get(query))])) + ' |')

lines += ['', 'Arabic and Japanese native-name live discovery currently cannot establish the Latin-script issuer domain from a documented alias. No English report is silently substituted. '
    'The independently fetched Japanese Toyota PDF passes offline v9 content verification, including deep consolidated statements and the audit near the end; this is **not** a live discovery pass. '
    'The Arabic Aramco reference visibly contains real consolidated financial tables, but damaged reading order/font extraction does not satisfy the current automated financial checks; it remains unverified. '
    'A rendered Aramco balance-sheet spread was visually reviewed without overriding application verification.', '',
    'The configured `BAAI/bge-small-en-v1.5` is an English embedding model. Non-English requests and non-Latin company names now skip that semantic fallback. Unicode lexical matching and live discovery remain available. '
    'A multilingual model, independently evaluated alias registry and compatible reindexing/dimension migration are still future work; no model was silently replaced. '
    'See the [official model card](https://huggingface.co/BAAI/bge-small-en-v1.5).', '',
    '### Final browser results and PDF evidence', '',
    'Fresh runs explicitly bypass the relevant report cache. Successful repeats require a cache hit and zero Exa requests. '
    'Preview, Open and Download are exercised in Chromium and their actual bytes are hashed against the verified PDF. '
    'The original final run was interrupted with `ERR_NETWORK_IO_SUSPENDED`; a resumed Japanese-only attempt also timed out with the UI back at account loading. '
    'These harness interruptions are preserved in `.local/*v9*-failure.json` rather than counted as successful searches.', '',
    '| Query | Discovered PDF / official page | Detected title/type | Actual reporting period; scope | Fresh result | Cache-enabled repeat | Exa fresh / repeat |',
    '| --- | --- | --- | --- | --- | --- | --- |']

all_cold = dict(cold)
all_warm = dict(warm)
all_cold.update(outcomes('existing-v9', 'cold'))
all_cold.update(outcomes('microsoft-v9-cover', 'cold'))
all_warm.update(outcomes('existing-v9', 'warm'))
all_warm.update(outcomes('existing-v9-final-resume', 'warm'))
all_warm.update(outcomes('microsoft-v9-cover', 'warm'))
cases = frozen + read('docs/evaluations/existing-regressions.json')['cases']
for case in cases:
    query = case['query']
    c, w = all_cold.get(query), all_warm.get(query)
    row = c or w or {}
    evidence = row.get('evidence') or {}
    url = row.get('url')
    period = evidence.get('reporting_period_description') or evidence.get('reporting_period_end_date') or evidence.get('period') or row.get('period')
    lines.append('| ' + ' | '.join(map(cell, [query, f'[PDF]({url})' if url else 'No verified PDF',
        evidence.get('detected_document_title', '') + ' / ' + evidence.get('detected_document_type', 'unverified'),
        f"{period or 'unverified'}; {evidence.get('financial_statement_scope', 'unverified')}",
        result(c), result(w), f"{c.get('provider_usage', {}).get('exa', '?') if c else '?'} / {w.get('provider_usage', {}).get('exa', '?') if w else '?'}"])) + ' |')

lines += ['', 'Physical PDF pages below identify actual content, including PDFs printed as two-page spreads. Each statement includes recorded row/figure evidence; audit evidence records issuer and period.', '',
    '| Query | Audit | Balance | Income | Cash flow | Notes |', '| --- | --- | --- | --- | --- | --- |']
for query, row in all_cold.items():
    if row['status'] != 'completed':
        continue
    sections = row['evidence']['financial_sections']
    lines.append('| ' + ' | '.join(map(cell, [query] + [sections.get(k, {}).get('pages') or sections.get(k, {}).get('page') for k in ['audit_opinion', 'balance_sheet', 'income_statement', 'cash_flows', 'notes']])) + ' |')

lines += ['', 'Final recorded provider totals (interrupted tasks without a terminal record are not included):', '']
for name, rows in [('Fresh', all_cold), ('Cache-enabled', all_warm)]:
    totals = {key: sum(row.get('provider_usage', {}).get(key, 0) for row in rows.values()) for key in ['exa', 'groq', 'embedding']}
    lines.append(f'- {name}: {len(rows)} terminal records; {totals}. Failed verification repeats can use discovery because there is no verified result to reuse.')
attempts = {}
for pattern in ['*v9*-cold-*.json', '*v9*-warm-*.json']:
    for path in ROOT.glob(pattern):
        task = read(path)
        if task.get('id') and task.get('query') and 'provider_usage' in task:
            attempts[task['id']] = task
totals = {key: sum(task['provider_usage'].get(key, 0) for task in attempts.values()) for key in ['exa', 'groq', 'embedding']}
lines.append(f'- All recorded v9 terminal attempts, including the superseded Microsoft pre-cover-OCR attempts: {len(attempts)} tasks; {totals}. Interrupted tasks without a saved terminal response have unknown counts and are not silently counted as zero.')
lines += ['', '### Recorded fresh-search rejections and source failures', '',
    'This includes rejected alternatives even when a later candidate succeeded. A source-resolution rejection is not a PDF-content rejection.', '',
    '| Query | Action / URL | Outcome / reason |', '| --- | --- | --- |']
for suite in ['unfamiliar-v9', 'unfamiliar-v9-resume', 'unfamiliar-v9-final-resume', 'existing-v9', 'microsoft-v9-cover']:
    for path in sorted(ROOT.glob(f'{suite}-cold-*.json')):
        task = read(path)
        if 'query' not in task:
            continue
        for action in task.get('completed_actions', []):
            if action.get('status') in {'completed', 'verified'} and not action.get('resource_failures'):
                continue
            lines.append('| ' + ' | '.join(map(cell, [task['query'], f"{action.get('kind')}: {action.get('argument')}",
                action.get('reason') or action.get('resource_failures') or action.get('status')])) + ' |')
lines += ['', '### Cache repair, negative checks and local validation', '',
    'The v9 audit inspected 17 old records: 14 revalidated and three quarantined when current source access failed (NEXT and Diageo connection timeouts; Sage HTTP 403). '
    'That describes audit-time state; later successful fresh discovery can repair the same entries. All original report IDs were preserved. '
    'Two saved relationships and 180 history relationships were unchanged, with before/after relationship hashes; two unrelated already-quarantined records remained unchanged. '
    'No account, schema or unrelated report deletion occurred. Audit evidence: `.local/unfamiliar-cache-repair-v9.json`.', '',
    'Actual Tullow 2023 and 2024 standalone sustainability PDFs still fail annual-report verification. Actual complete annual reports containing sustainability sections pass; the Diageo full report passes and its extract fails. '
    'Regression tests cover each missing financial section, figure-free indexes, old-period tables behind current covers, wrong-issuer audits, mixed scopes, native statement titles, submission wrappers, stale HTML, authority lookalikes and cached records lacking mandatory content.', '',
    '**Validation:** 198 Python tests passed, four opt-in tests skipped; the secure Chromium runtime test was enabled. 18 desktop/mobile UI fixture tests passed. TypeScript no-emit and Ruff passed. '
    'One upstream Starlette/httpx deprecation warning remains. See `.local/unfamiliar-tests-final.log` and `.local/unfamiliar-ui-tests.log`. '
    'Windows/full Chromium and future Render Linux/Node/browser dependencies remain documented in `docs/RENDER.md`; no hosting change was made.', '',
    '**Final live limitations:** Diageo, Sage and NEXT returned `source_unavailable` in both fresh and cache-enabled attempts. Their prior downloaded PDFs pass offline v9 content checks, but current access failures prevent live verification and cache reuse. '
    'Microsoft initially failed because the official company downloads contain DOCX and the discovered SEC PDF has an image-only cover. Independent inspection showed a genuine 96-page Annual Report 2023, not an extract. '
    'General bounded OCR now recovers sparse opening image pages; the full issuer, period, financial-content and language checks still apply. The equivalent heading “Cash Flows Statements” is recognized. '
    'The SEC report independently passes consolidated financial checks: audit 89, balance 52, income 50, cash flows 53 and notes 55; year ended 30 June 2023. The browser table records the final retest rather than treating this independent check as live discovery. '
    'The final Microsoft fresh search and cached repeat both passed all three PDF delivery controls. Final live success is ten of thirteen earlier cases and three of five frozen unfamiliar cases. '
    'All successful PDF controls match the verified hash. The final downloaded PDFs are independently re-read in `.local/v9-downloaded-content.json`; the three new successful reports also match the independently established reference bytes.', '',
    '**Remaining limits:** native-name-to-Latin-domain aliases, damaged Arabic PDF extraction, broader languages/accounting layouts and authority registries, and inaccessible sources. '
    'Official DOCX/HTML is not relabelled PDF; access-denied sources remain restricted. The five-company frozen sample cannot establish worldwide coverage.', '',
    'Local website: http://127.0.0.1:5173/ ; API: http://127.0.0.1:8000/ .', '<!-- unfamiliar-v9-end -->', '']

path = Path('docs/VERIFICATION.md')
existing = path.read_text(encoding='utf-8')
start, end = '<!-- unfamiliar-v9-start -->', '<!-- unfamiliar-v9-end -->'
if start in existing:
    existing = existing[:existing.index(start)] + existing[existing.index(end) + len(end):].lstrip('\n')
at = existing.index('<!-- reliability-v7-start -->')
existing = existing[:at] + '\n'.join(lines) + '\n' + existing[at:]
existing = existing.replace('Updated 17 October 2026 (Asia/Calcutta).', 'Updated 18 October 2026 (Asia/Calcutta).', 1)
existing = existing.replace('Current policy: **idf-pdf-v7**.', 'Historical policy for this section: **idf-pdf-v7**.')
path.write_text(existing, encoding='utf-8')
