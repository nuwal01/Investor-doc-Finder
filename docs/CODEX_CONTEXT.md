# IDF context

Start with [IDF 2.1 status](IDF-2.1-STATUS.md). Use [API](API.md) for the route contract and [Render](RENDER.md) for staging isolation. Earlier “2.2” labels refer to a dated investigation. The manual CI workflow is present. A Git checkout requires a source comparison against the release ZIP before reusing its evidence.

PDF retrieval (26 October): [investigation and validation](evaluations/pdf-retrieval-2026-10-26.md) covers historical body deadlines, bounded same-task PDF reuse, connect/read limits and cancellation diagnostics. Overall fetch deadline and strict verification are unchanged; no first-download speedup is established.

For first-search diagnostics read [first-search findings](evaluations/first-search-2026-10-25.md) and [operations](OPERATIONS.md) for measured retries and diagnostics. Preserve the pending-alternate-query scheduler guard, outage-safe evidence handling, exact-cache precedence over negative reuse and bounded task-local inspection/denial reuse. Network variability remains; do not infer first-search reliability from catalogue hits or fixtures.

Investor Doc Finder finds official annual financial-report PDFs for one issuer and reporting period, then delivers only verified report IDs to signed-in users. See [requirements](PRD.md) and [module inventory](PROJECT_STRUCTURE.md).

Start at `web/src/App.tsx` and `web/src/api.ts` for UI requests; `src/api/app.py` and `src/api/main.py` for HTTP routes; `src/api/tasks.py` and `src/agent/controller.py` for execution; `src/agent/factory.py` for wiring; `src/tools/verifier.py` for acceptance; `src/memory/catalogue.py` for shared records. CLI entry: `src/cli.py`.

- [Architecture diagrams](ARCHITECTURE.md) · [execution flows](FLOW.md) · [guardrails](GUARDRAILS.md) · [decisions](DECISIONS.md)
- [Verification and evidence](VERIFICATION.md) · [integration details](INTEGRATIONS.md) · [local setup and checks](README.md) · [pending work](TODO.md) · [separate staging](RENDER.md)

Critical constraints: verify real annual-report identity, official provenance, issuer, period, language and complete financial statements; reject wrong-type and incomplete PDFs. Cache reuse requires current evidence and freshness; delivery checks current evidence and SHA-256. Keep Preview/Open/Download on the same report-ID PDF endpoint. Preserve SSRF defenses, owner-only data, and provider budgets. Do not treat synthetic or browser-mocked tests as live discovery.

Focused checks: `.venv/Scripts/python.exe -m pytest tests/test_agent.py tests/test_pipeline.py tests/test_api.py tests/test_evidence_features.py -q`; `npm.cmd --prefix web run test` (inspect `web/package.json` for exact scripts); see README for browser and database setup. Run only the relevant subset after changes.

Historical gaps recorded in [TODO.md](TODO.md) and [docs/VERIFICATION.md](VERIFICATION.md): delivered signup/recovery emails need controlled-inbox acceptance; Arabic Aramco financial completeness remains unresolved; issuer-country extraction has limited language coverage; active HTTP tasks are process-local. Evidence there is dated; recheck before claiming current live behavior.
