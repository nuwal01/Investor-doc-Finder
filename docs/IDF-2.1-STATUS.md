# IDF 2.1 release status

**31 December 2026 · Staging blocked · Production acceptance open**

[Clerk preview acceptance](evaluations/IDF-2.1-PREVIEW-ACCEPTANCE.md) supersedes earlier preview Auth and origin instructions. The supplied frontend returned 200. Render CORS blocked both health and search. Clerk trust, hosted ownership checks and a new preview deployment remain pending.

The [31 December consolidated deployment handoff](evaluations/final-staging-handoff-2026-12-29.md) is the historical source for the release candidate, Vercel/Render settings, Linux qualification workflow, free-email options and approval actions.

This is the current release record. Dated evaluations describe what their authors observed at the time. IDF 2.1 has no verified staging deployment, deployment ID or application image digest. There is no production approval.

## Qualification, 31 December

Branch c80b784 passed matched native Arabic OCR, English OCR, PDF and embedding probes on Linux AMD64 and ARM64. Both architectures previously failed Node CodeRange allocation. Chromium remains blocked by clone(CLONE_NEWUSER) returning EPERM under Docker 28.0.4 built-in seccomp. The updated candidate has not passed full Linux acceptance. See the handoff for traces and the current checksum.

## Qualification, 30 December

Dedicated branch idf/2.1-staging-qualification at a98d2ba. Windows passed 473 twice with 30 skips per run. GitHub AMD64 built both images. Sandbox unavailable, smoke failed, both cohorts 0/20, verification 479 passed, 13 browser failures, 11 skipped. OCR and shell fixtures passed. Require a sandbox-compatible runner and qualifying free compute before staging. See the handoff above for the superseding ZIP and evidence.

## Authentication update, 28 December

### Backend alternate-query regression, 29 December

Two complete backend runs after the fixture correction each passed 465 tests with 30 skips. Durations were 184.88 and 165.43 seconds. Evidence is retained in `.local/alternate-final1.log` and `.local/alternate-final2.log`. Both runs disabled live Auth and paid-provider tests. Skips also include opt-in Chromium lifecycle tests and POSIX-only checks.

The alternate-query regression combined a five-second controller fixture deadline with real PDF subprocess startup and verification. Its discovery provider, catalogue and document fetches are local fixtures, Groq is disabled, and each test creates fresh provider and catalogue state. The full-suite failure returned the controller's execution-limit status while isolation passed. Timing sensitivity at the subprocess boundary is the supported explanation. The original run lacks per-stage timing needed to identify the precise Windows scheduling delay.

The test now mocks only `src.runtime.parser.verify_content`, invoking the same PDF verifier content logic in process. It retains the real inspector and catalogue, verifies two discovery calls and the search/inspect/search/fetch sequence, and additionally asserts the requested PDF URL. Production search behavior, deadlines and security controls are unchanged. Existing PDF worker integration coverage remains in the suite.

Browser regression passed 74 tests. Four configuration tests, TypeScript, Ruff and a guarded production frontend build passed. Ten loopback API integration checks passed using the existing synthetic frontend build. Evidence is in `.local/alternate-browser.log` and `.local/alternate-integration.json`. A preliminary generic verifier substitution failed catalogue acceptance and was replaced before both final runs.

Linux qualification remains deferred/open. The final candidate still requires non-root Chromium sandbox proof, production smoke, both startup cohorts, full Linux verification with corrected shell/OCR fixtures, and effective resource/network limits on a suitable runner. Render staging also requires target capacity confirmation, existing-project worker authorization and hosted Auth/email acceptance. The 31 December candidate includes this correction.

**Local API connectivity incident remains open on the original listener.** Before probing, local logs showed two 503s each on history, saved reports and search. Port 8000 belonged to a Python process under the restricted sandbox identity. Its health endpoint reported configuration present, yet an intentionally invalid synthetic bearer returned 503 with the original banner. The old FastAPI dependency used that detail for any HTTP transport failure or unexpected upstream status other than 401/403. It runs before private data access. There is no separate profile endpoint.

The same verification code and public project settings returned a connection error (503) under the restricted account and the expected denial (401) under normal Windows networking. TCP was denied in the former and TLS 1.3 verified in the latter. This reproduces a backend network failure independently of login. The old process did not log the exception for each historical request. The supplied password-grant 400s are a separate issue.

After approval for the normal development worker and its possible hosted writes, recheck the listener identity, preserve its logs and restart the development API in a network-enabled environment. Do not rely on stale PID files. Require `/api/ready` to return 200, a deliberately invalid bearer to receive 401 and an authorized isolated account to complete login, reload, search and logout. The local launcher now checks dependency readiness for configured Supabase. Its syntax parsed, but Windows signature policy blocked launcher execution. No policy was changed.

Local regression evidence from the follow-up includes 109 backend passes and one intentionally skipped live Auth test. A temporary Python environment referenced existing packages so the isolated PDF worker could load them without inheriting PYTHONPATH. The built frontend and loopback Uvicorn passed 10 checks including session restoration before protected search (`.local/auth28-check.json`). Auth, catalogue and discovery were simulated there. No inbox delivery or hosted session is established.

Final desktop and mobile browser run with synthetic identities and mocked HTTP passed 74/74 (`.local/auth28-final.log`). TypeScript, Ruff, the isolated build and four public configuration tests passed. Earlier runs below overlap these results.

Earlier local checks. 19 backend Auth tests and four public configuration tests passed. Desktop Chromium with the real JS client and simulated HTTP passed 18 of 20 on the expanded run. Two error-code checks failed because the simulated cross-origin response hid the SDK version header. After exposing it in the fixture, all six affected signup and recovery checks passed, including both failures. TypeScript and the isolated Vite build passed. These runs overlap and do not certify hosted login.

[Read-only Auth checks](../supabase/README.md#auth-diagnostics) confirmed email signup with confirmation. The owner account's HTTP 400 remains unexplained. Dashboard review, authorized inbox and account tests, a fresh candidate and Linux qualification are outstanding.

## Release identity

| Evidence | Finding |
| --- | --- |
| Candidate | IDF 2.1 at c80b784 on idf/2.1-staging-qualification. All 133 inputs matched the manifest. Current ZIP is .local/candidates/idf-2.1-7120fdbde4b1d9e5.zip. SHA-256 is 7120fdbde4b1d9e5b21382054a6f67f0583e055b91f5b541d51c58e1794ea614. |
| Qualification | Native production builds and targeted OCR passed on AMD64 and ARM64. The prior full Linux suite had 479 passes, 13 browser failures and 11 skips. On both architectures Docker denied Chromium user namespace creation. Full acceptance on the corrected candidate remains open. |
| Legacy Render service | The [22 December audit](evaluations/render-existing-service-audit-2026-12-22.md) recorded `Investor-doc-Finder` on `7e5f59b` with auto-deploy from `main`. Its current live revision is unknown. Treat it and unrelated n8n services as out of scope. |

## What works locally

- Natural-language input, clarification, optional country/language/period/scope filters, bounded discovery, cache checks and issuer verification. Only complete official annual financial reports qualify. Unsupported or inaccessible sources can end without a report.
- Verified report evidence, statement navigation, owner-scoped history, saves and feedback. The client pins the displayed revision and checks the returned PDF digest. The API refetches safely and verifies bytes before delivery.
- Local Auth fixtures cover anonymous denial, account switching and private workspace state. Embedded PostgreSQL tests exercise row ownership, grants, job leases and privileged operations. Hosted proof is still required.

## Recorded tests

Latest retained Windows backend run passed 475 with 30 skips and one warning. Earlier desktop/mobile browser acceptance passed 74 fixture cases. Loopback FastAPI integration passed ten scenarios including PDF byte equality. Four frontend configuration cases passed in the later run. The broader seven-case configuration/lifecycle suite and 20 local SQL/RLS checks have separate scopes. Local production frontend build, TypeScript and Ruff passed. Hosted acceptance remains open.

### Historical December baseline

The latest complete application evidence is from **23 December 2026**. On 28 December, 14 focused backend configuration checks and seven frontend configuration and lifecycle tests passed again. These overlap the retained results below. [Evidence locations and test boundaries](VERIFICATION.md#candidate-evidence)

| Area | Result | Scope |
| --- | --- | --- |
| Backend | 483 passed, 7 skipped, 0 failed, 1 warning | Windows. Skips cover three paid discovery cases, one hosted Auth/RLS case and three POSIX wrapper tests. Starlette test-client deprecation warning. |
| Browser | 62 passed | Desktop/mobile Chromium with mocked API and Auth. |
| Built frontend and FastAPI | 9 scenarios passed | Loopback HTTP with fixture Auth, stores and sources. All three PDF controls yielded the same SHA-256. |
| Frontend configuration and lifecycle | 7 passed | Five Vite/listener cases plus two harness cases rerun from the repository root after a working-directory error. |
| Database | 20 passed | Two local policy and inspection suites. The 21 December full run passed 21 including a separate synthetic recovery test with three restores. |
| Build and lint | Passed | Clean TypeScript/Vite Render build with synthetic public inputs on Node 24.16.0, Ruff, lock and 63 installed Python package checks. |
| Runtime and packaging | Passed locally | Windows PDF parsing, malformed input rejection, brokered Chromium, English OCR, Arabic engine and offline embeddings. Three Linux/AMD64 base manifests resolved. Wrapper control flow used a Docker stub. |
| Live-source reference | Verified 21 December | RR Kabel FY 2021–2022, English consolidated. Real source and protected API bytes matched across controls with fixture identity and private storage. |
| Dependency and secret checks | Security review open | npm reported zero advisories for web and database tests. Python reported one medium advisory. Private-value and build-canary checks found zero leaks in tested inputs and assets. |

## Acceptance by environment

| State | Scope and remaining proof |
| --- | --- |
| Completed and verified | Candidate integrity, source comparison and the local checks above. |
| Completed locally, staging unverified | Search, PDF delivery, access controls, startup rejection, readiness transitions and shutdown. Windows resource probes do not establish Render capacity. |
| In progress | Release preparation and security review. Pillow 13.0.0 is pulled in by FastEmbed. No use of the affected `ImageMath` operations was found in IDF. The advisory lists no patched version at review. Recheck before promotion and record remediation or an explicit risk decision. [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) |
| Blocked | External Linux/AMD64 image qualification, approved image delivery and frontend source, separate Render API and qualifying free compute, its HTTPS origin and shared-project isolation with authorized worker access. The prior Linux images failed sandbox and runtime gates. |
| Deferred | Local WSL investigation closed by owner on 21 December. Hosted migration-ledger access is deferred. The [metadata-only inspection](evaluations/supabase-hosted-inspection-handoff-2026-12-14.md) awaits evidence of a supported access route. |
| Not yet tested on target | Hosted signup and recovery email, two-account RLS, Chromium sandbox, load, dependency outages, monitoring and alerts, isolated provider restore, rollback and production operations. |

**Known limitations.** One process holds interactive tasks and quotas. Restarts lose active progress. Windows startup delays and an earlier cleanup overrun remain unexplained. Scanned tables, incomplete issuer-country evidence and ambiguous or colliding company/basis records need care. Krishana Phoschem remains unverified. The Arabic Aramco case lacks reliable table evidence. [Investigation](evaluations/chromium-reliability-investigation-2026-12-14.md)

## Staging acceptance checklist

Vercel serves the frontend at https://idf.pntr.dev. The planned separate Render API is IDF-2.1-Staging. Its HTTPS origin is pending. The existing shared Supabase project requires an approved staging isolation and worker access plan. [Staging runbook](RENDER.md)

- [ ] **First, before pushing**, confirm an authorized source destination outside the legacy auto-deploy branch. Record the chosen source revision and compare all build inputs with the ZIP. Review line-ending differences explicitly.
- [ ] Obtain a runner supporting the required Chromium sandbox. Build both targets, verify the effective offline limits, pass the smoke test, two 20-launch cohorts, sandbox attestation and full Linux suite. Retain failures, IDs, dependency inventory, SBOM and scan. [Runner handoff](evaluations/linux-amd64-final-runner-handoff-2026-12-22.md)
- [ ] Review the exact Git revision, image scan and deployment identity. A private registry requires approval only if image delivery is selected.
- [ ] Approve staging services, region, budget and HTTPS origins. Confirm isolated schema, effective grants, Auth callbacks and worker rights before boot. Separate approvals govern provisioning, writes, email and cleanup. [Database checks](../supabase/README.md)
- [ ] Verify the target runtime sandbox, startup, health, CORS, SPA deep links, authenticated search, PDF hashes, owner isolation, failure handling and shutdown. Capture deploy IDs and sanitized logs.

## Production readiness checklist

- [ ] Complete staging acceptance and verify production-specific schema, privacy, authentication, email, secret separation and approved infrastructure.
- [ ] Restore a real backup into a separate empty destination. Validate schema, ownership, Auth coverage and data integrity. Measure recovery point and time against agreed objectives and rehearse compatible app rollback. [Recovery procedure](OPERATIONS.md#backup-and-isolated-restoration)
- [ ] Measure concurrency, cold starts, resource peaks, rate limits, worker cleanup and outage recovery on the intended host. Demonstrate alert delivery and safe log retention.
- [ ] Resolve outstanding release risks and record explicit production approval for the exact artifacts and destination. [Roadmap](evaluations/production-acceptance-roadmap-2026-11-12.md)
