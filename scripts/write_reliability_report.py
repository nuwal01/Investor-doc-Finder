"""Publish the observed live matrix from validated local browser artifacts."""
import json
from pathlib import Path

summary = json.loads(Path('.local/reliability-final-summary.json').read_text(encoding='utf-8'))
rows = [row for suite in summary['suites'].values() for row in suite['results']]


def cell(value):
    return str(value or '—').replace('|', '\\|').replace('\n', ' ')


lines = [
    '<!-- reliability-v7-start -->',
    '## General search reliability follow-up — 17 October 2026',
    '',
    'Current policy: **idf-pdf-v7**. The existing application and architecture were retained. '
    'The final matrix below uses actual browser searches, live providers and official HTTP responses. '
    'Fresh searches explicitly bypassed relevant report-cache entries while retaining company memory; '
    'cache-enabled repeats then exercised normal reuse. No answer URLs were seeded in production discovery.',
    '',
    '### Established causes and general fixes',
    '',
    '| Area | Diagnosis and implemented correction |',
    '| --- | --- |',
    '| Siemens | Broad investor pages queued fact sheets, equity stories and press-conference PDFs before report archives. '
    'DOM-order truncation hid useful navigation and one queue could consume the entire budget before an alternate query. '
    'The controller now ranks provider hits and page links together, ranks before navigation truncation, and reserves alternate queries after five non-search steps. '
    'A generic “Report for fiscal …” cover still requires an official annual-report link and complete audited financial contents. |',
    '| Sage and NEXT | PDF drawing order placed financial headings after tables. Coordinate-ordered text blocks now preserve visually ordered headings without interleaving audit columns. '
    'Numerical-row and financial-term requirements remain in force. |',
    '| Tesco and Infosys layouts | Tesco uses “Notes to the Group financial statements”; Infosys uses “Overview and Notes …” and balance sheets split across explicitly labelled continuation pages. '
    'The recognizer supports those general headings and only joins an immediately adjacent continuation of the same statement. '
    'Substantive explanatory prose is required for notes; a financial-section index cannot qualify. |',
    '| HTTP 403 listings | Tesco, Unilever and Infosys listing pages returned 403 while official direct PDF endpoints were publicly accessible. '
    'Search PDF hits were previously discarded until an HTML page established the company. A company-matching official-domain PDF can now establish identity only after full PDF verification. '
    'Officially linked external hosts still require reread official-page provenance. No cookies, user-agent disguise, proxies or access-control bypasses were added. |',
    '| Microsoft | The official HTML report links to a download center whose annual-report and 10-K downloads are DOCX archives. '
    'The verifier inspects actual bytes, records the non-PDF format, and never treats MIME or the requested type as proof. '
    'Download-center HTML is navigation. Failed PDF searches can offer inspected official report pages separately, without verified-PDF controls. |',
    '| Transient failures | One connection-failure retry is allowed per task within the existing step/time budget. '
    'HTTP 403, prohibited destinations, size restrictions and verification failures are not retried as transient connections. '
    'Unavailable sources produce source_unavailable rather than report_not_found. |',
    '',
    '### Final sequential browser matrix',
    '',
    '| Query | Discovered PDF / official page | Document title / type | Reporting period | Fresh discovery | Cache-enabled repeat |',
    '| --- | --- | --- | --- | --- | --- |',
]
for row in rows:
    pdf = row.get('url')
    if pdf:
        link = f'[Official PDF]({pdf})'
        title = row.get('title', '')
        # A disclaimer can precede the actual cover; use its explicit report title
        # rather than presenting the entire disclaimer as the bibliographic title.
        if title.startswith('Disclaimer'):
            title = f"{row['resolved_company']} Annual Report and Accounts {row['interpreted_request']['period_end_year']}"
        title = title[:180] + ('…' if len(title) > 180 else '')
        title += '; ' + row.get('detected_type', '').replace('_', ' ')
        period = row.get('reporting_period') or row.get('period')
    else:
        pages = row.get('official_report_pages', [])
        link = f"[Official report page]({pages[0]['url']})" if pages else 'No verified PDF'
        title = 'No verified PDF; official downloads are Word (DOCX)' if row.get('non_pdf_downloads') else 'No verified PDF'
        period = f"{row['interpreted_request']['period_end_year']} requested; PDF period unverified"
    fresh = 'Passed' if row['fresh_status'] == 'completed' else row['fresh_status']
    cached = 'Reused same verified PDF' if row['cached_status'] == 'completed' else row['cached_status'] + '; no PDF cached'
    fresh += f"; Exa={row['fresh_provider_usage']['exa']}, Groq={row['fresh_provider_usage']['groq']}"
    cached += f"; Exa={row['cached_provider_usage']['exa']}, Groq={row['cached_provider_usage']['groq']}"
    lines.append('| ' + ' | '.join(map(cell, [row['query'], link, title, period, fresh, cached])) + ' |')

lines += ['', 'Official-source failures and candidate rejections remain visible in task evidence. '
    'No search-provider error is inferred from an official website HTTP failure.', '',
    '| Query | Source failure / rejected candidate before completion |', '| --- | --- |']
for row in rows:
    failures = [f"{action['argument']}: {action.get('reason', action['status'])}"
        for action in row.get('source_failures', [])]
    failures.extend(f"{outcome['url']}: {outcome.get('reason', 'Verification failed')}"
        for outcome in row.get('verification_outcomes', []) if not outcome.get('verified'))
    lines.append('| ' + cell(row['query']) + ' | ' + cell(' / '.join(failures) if failures else 'None recorded in final fresh run') + ' |')

lines += ['', '### PDF contents and delivery evidence', '',
    'For every successful fresh and cache-enabled row, the browser clicked **Preview, Open and Download**. '
    'The preview Blob, opened Blob and actual downloaded bytes all matched the verified SHA256. '
    'The downloaded files were parsed independently, with cover, audit, statements and notes examined; '
    'rendered cover/audit/financial pages were visually inspected. Page numbers below are physical PDF pages, including spreads.', '',
    '| Query | Pages | Audit | Income | Balance sheet | Cash flows | Notes |',
    '| --- | ---: | ---: | ---: | --- | ---: | ---: |']
for row in rows:
    if not row.get('sections'):
        continue
    sections = row['sections']
    def page(key):
        section = sections[key]
        return ', '.join(map(str, section.get('pages', [section['page']])))
    lines.append('| ' + ' | '.join(map(cell, [row['query'], row['pages'], page('audit_opinion'),
        page('income_statement'), page('balance_sheet'), page('cash_flows'), page('notes')])) + ' |')

lines += ['', '### Provider counts and limitations', '']
for mode, usage in summary['provider_totals'].items():
    lines.append(f"- Final {mode} matrix: Exa={usage['exa']}, Groq={usage['groq']}; local embedding invocations={usage['embedding']}.")
if summary.get('earlier_concurrent_provider_totals'):
    usage = summary['earlier_concurrent_provider_totals']
    lines.append(f"- Earlier concurrent fresh matrix: Exa={usage['exa']}, Groq={usage['groq']}; local embedding invocations={usage['embedding']}.")
lines += [
    '- These counts include unsuccessful searches and Microsoft rediscovery. A successful cache hit uses zero providers. '
    'No negative or non-PDF result is cached as a verified report.',
    '- The application retains its 18 tool-step, 10 Exa/Groq-call and 120-second limits, with at most three planned search queries '
    'and one task-level transient-source retry. Local embeddings are counted separately from external provider calls.',
    '- Earlier concurrent acceptance attempts encountered connection timeouts on large PDFs and a preview timeout. '
    'Those failures are preserved in `.local/reliability-concurrent-*/`; they are not counted as passes or hidden by the final sequential reruns. '
    'Concurrency and external availability can still affect reliability. Five manual Exa diagnostic queries were also used before implementation; '
    'final-matrix counts above are acceptance counts, not a claim about total historical provider spending.',
    '- **Microsoft remains unresolved as a PDF result.** Its official report HTML is available, but the inspected official downloads '
    'contain Word bytes. A discovered investor-hosted PDF endpoint returned 403 during diagnosis and was not bypassed. '
    'Both browser runs show the format/availability explanation and official report-page links; neither offers verified Preview/Open/Download controls. '
    'The official HTML financial review identifies the year ended 30 June 2023; that is separate from PDF verification.',
    '- HTTP 403 responses remain access restrictions. Accessible public official PDFs can pass independently; '
    'otherwise the result is source unavailable. The tested cases do not establish universal company, layout, language or source coverage. '
    'Fully image-only PDFs and broader non-English layouts remain limitations.',
    '', '### Cache repair, regression checks and artifacts', '',
    'The v7 audit revalidated nine eligible records in place. All 129 existing history links and both saved-report links '
    'had identical before/after relationship hashes; original report IDs were preserved. The two unrelated quarantined rows '
    'were unchanged. `.local/reliability-cache-repair-v7.json` records the proof. No accounts, reports, history or saves were deleted. '
    'Lookup, browser cards and protected PDF delivery require the current verification version; stale verification cannot authorize delivery.',
    '',
    'The actual Tullow 2023 and 2024 standalone Sustainability Reports were fetched and rejected under v7. '
    'The complete Tullow annual report passes with its sustainability sections. The actual Diageo financial extract remains rejected '
    'while the full annual report passes. Regression coverage includes wrong types, full URDs versus extracts, narrative financial references, '
    'notes indexes, visual drawing order, explicitly continued statements, company resolution, clarification completion, stale caches, '
    'direct official PDF discovery, reserved alternate searches, source-unavailable classification and non-PDF downloads.',
    '',
    'Validation: **160 Python tests passed**, four opt-in live/Auth tests deselected; the real Chromium secure-fetch regression '
    'was enabled with mocked network responses. **18 desktop/mobile browser fixture tests passed**; TypeScript and Ruff passed. '
    'Fixture results are separate from the live acceptance matrix. No production build or deployment was performed.',
    '',
    'Current live evidence: `.local/reliability-final-summary.json`, `reliability-sequential-runs.json`, '
    '`{accuracy,additional,unseen,holdout}-browser-{cold,warm}.json`, per-query task JSON, downloaded PDFs and screenshots, '
    'and `*-cold-pdf-inspection.json`. `scripts/run_reliability_browser.mjs` runs the real interface sequentially; '
    '`scripts/summarize_accuracy.py` validates policy versions, cache usage and all PDF hashes before this matrix is written. '
    'Earlier v6 JSON snapshots are preserved in `.local/reliability-v6-baseline/`; current same-named artifacts describe v7.',
    '',
    'Windows full Chromium installation and future Render Node/Chromium/Linux-library/Tesseract requirements remain documented '
    'in [README.md](../README.md) and [RENDER.md](RENDER.md). The Render runtime has not been deployed or validated. '
    'Browser fallback requests still pass through the DNS-pinned secure fetcher with public-address, redirect, byte and time protections.',
    '',
    'Local website: **http://127.0.0.1:5173/**; API: **http://127.0.0.1:8000/**. Both servers are left running. No push or deployment.',
    '<!-- reliability-v7-end -->', '',
]
target = Path('docs/VERIFICATION.md')
original = target.read_text(encoding='utf-8')
if '<!-- reliability-v7-start -->' in original:
    start = original.index('<!-- reliability-v7-start -->')
    end = original.index('<!-- reliability-v7-end -->') + len('<!-- reliability-v7-end -->')
    original = original[:start] + original[end:].lstrip('\n')
original = original.replace('Updated 16 October 2026 (Asia/Calcutta).', 'Updated 17 October 2026 (Asia/Calcutta).')
original = original.replace('## Final live browser results — policy idf-pdf-v6', '## Previous live browser baseline — 16 October, policy idf-pdf-v6')
original = original.replace('## Additional companies and remaining discovery limitations', '## Previous additional-company results — 16 October')
original = original.replace('## Accuracy regression checks', '## Previous accuracy regression baseline — v6')
original = original.replace('The current verification policy is `idf-pdf-v6`', 'The current verification policy is `idf-pdf-v7`')
position = original.index('## Annual-report accuracy investigation')
target.write_text(original[:position] + '\n'.join(lines) + original[position:], encoding='utf-8')
print(f'Wrote {len(rows)} observed query rows to {target}')
