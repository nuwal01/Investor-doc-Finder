# Project structure and architecture

## Report feature modules — 23 October 2026

- `src/agent/constraints.py`: explicit filter merge and result enforcement; models in `state.py`.
- `src/tools/report_evidence.py`, `jurisdiction.py`: versioned physical-page navigation and conservative issuer-country evidence.
- `src/memory/feedback.py`: owner-token feedback and privileged durable-job operations.
- `src/api/revalidation.py`: serial leased worker using the existing strict verifier and secure fetcher, without discovery/model calls.
- `web/src/ReportEvidence.tsx`, `ReportIssue.tsx`, `SearchFilters.tsx`: stored evidence, private feedback and optional constraints. `ReportCard.tsx` remounts the secure PDF viewer per destination.
- Versioned `report_issues_revalidation` and `revalidation_review_cooldown` migrations: owner RLS, private authenticated submission, durable work and 24-hour cooldown.
- `scripts/backfill_report_evidence.py`: dry run by default; `--enqueue --limit 20` queues at most 20 eligible existing reports without resetting jobs.
- `scripts/check_report_features.mjs`, `check_filters_feedback.mjs`, `check_feature_pdf_contents.py`: real browser and downloaded-content acceptance, with credentials confined to ignored local files.
- `tests/test_evidence_features.py`, `tests/db/policies.test.mjs`, `web/tests/workspace.spec.ts`: feature, database boundary and desktop/mobile regressions.

The agent owns the search workflow. HTTP routes and React components submit requests and display state; they do not decide whether a report qualifies.

| Path | Responsibility |
| --- | --- |
| `src/agent/` | Typed task state, deterministic interpretation, bounded execution loop, action selection and stopping |
| `src/tools/` | Exa discovery, official HTML inspection, safe network fetches, PDF evidence extraction |
| `src/models/` | Groq structured responses and a lightweight metadata embedding model |
| `src/prompts/` | Instructions and schemas that treat retrieved material as untrusted |
| `src/memory/` | Canonical companies, exact/vector report retrieval, freshness, and shared search coordination |
| `src/api/` | FastAPI routes, Supabase token validation, progress, private history/saves, report-ID PDF delivery |
| `src/config/` | Environment settings and execution limits |
| `web/` | React/TypeScript/Vite workspace, auth, progress, results, history, saves, and preview |
| `supabase/` | Versioned isolated schema migrations, RLS and retrieval/coordination functions |
| `tests/` | Fixture-based tool, agent, API and integration tests plus opt-in live tests |
| `docs/` | Requirements, integration decisions, setup, verification and future hosting |
| `scripts/` | Local setup and verification helpers |

## Data flow

Browser → Supabase Auth → bearer-authenticated FastAPI request → independent agent → exact catalogue → semantic candidate lookup with exact validation → bounded Exa/official-page/PDF loop → verified shared metadata and evidence → owner-only history → progress and result UI.

PDF controls request a verified report identifier from the backend. The backend revalidates network destinations and document content before delivery. A user cannot supply an arbitrary download URL. Shared metadata is separated from personal search text and ownership records.

## Implemented decisions

- Keep the existing code and frontend/API runtime local. No deployment or GitHub push. The explicitly authorized dedicated hosted Supabase project holds the IDF schema and acceptance data.
- Use Supabase Auth and PostgreSQL for configured accounts and persistence. Missing configuration displays a connection notice and does not permit fake accounts. Fixtures belong to tests and injected test services.
- Embed public report metadata with BAAI/bge-small-en-v1.5 (version 1.5), 384 dimensions, via locked FastEmbed 0.9.1 on CPU. Exact lookups are attempted first. Semantic company suggestions require explicit confirmation before exact identity/type/period/language checks return a report.
- Latest-report discovery has a shorter freshness window than fixed-period records. Stale content must be checked before reuse.
- Coordinate identical tasks in process and use a database lease in persistent mode; retain no permanent negative cache for provider outages.

## Entry points and state

- `src/api/app.py` exposes the FastAPI ASGI application; `main.py` implements routes and lifespan-managed services.
- `src/agent/factory.py` composes provider tools independently of HTTP; `src/cli.py` runs that same agent locally.
- `src/agent/state.py` defines requests, companies, reports, actions and tasks. Tasks include progress, candidates, completed actions, verification outcomes, provider attempts and a final status.
- `src/memory/catalogue.py` implements exact/vector retrieval, semantic company suggestions and expiring discovery leases. `personal.py` forwards the validated user's JWT for history/saved operations.
- `web/src/App.tsx` controls workspace views and task polling. `AuthDialog.tsx` handles account flows; `ReportCard.tsx` fetches protected PDF blobs by report ID.
- `tests/db/` executes versioned migrations and policies in PostgreSQL/pgvector with an Auth shim. `web/tests/` runs real browser checks with explicitly mocked Auth/API HTTP.

Active HTTP task progress is bounded, owner-scoped, and held in one API process. Supabase persists verified reports, companies, history, and saved records. A restart loses active HTTP tasks; a retry can reuse persistent verified reports. Multiple worker routing/durable task state is future work.
