# Architecture

> **2.1 preview update.** [Clerk session and database flow](architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

As of 31 December, Linux Arabic OCR runs native Tesseract with pinned Arabic data inside the parser budget. Windows uses Tesseract.js. The Vercel frontend calls a separate Render staging API over HTTPS and uses the existing Supabase project for Auth. Hosted qualification remains open. See the [release status](IDF-2.1-STATUS.md).


## IDF 2.1 deployment boundaries

The [staging topology](RENDER.md) separates static browser assets, one image-backed API instance and one isolated Supabase project. The API process owns interactive tasks, admission limits and a serial revalidation worker. Supabase persists catalogue evidence, private history, saves, feedback, leases and jobs. PDF blobs are fetched on demand. No persistent API disk is planned.

The browser supplies the expected digest with a verified report ID. Both sides check the bytes. A newer revision can reuse the same ID, so a mismatch returns a conflict before fetching. See [API](API.md) and [current acceptance](IDF-2.1-STATUS.md). The dated engineering notes below explain how the runtime evolved.

13 November 2026 — English OCR remains inside the isolated PDF worker. It selects a preinstalled native Tesseract executable on either OS and invokes it without a shell; Windows falls back to the existing policy-governed Windows.Media.Ocr helper only when native OCR is absent. Engine/data provisioning is an operator prerequisite, never a request-time download. Required/unresolved page metadata separates unavailable extraction from financial-content rejection. No process topology, resource limit or acceptance standard changed. [Batch 4B evidence and untested engine gate](evaluations/batch4b-safe-ocr-2026-11-13.md).

10 November 2026: browser rendering optionally accepts a bounded `BrowserDiagnostics` collector. Node emits sanitized lifecycle timings only when requested; normal fetch/result brokering and teardown remain intact. Manual Linux CI drafts use existing Docker targets with mounted validation helpers; they are not executed infrastructure. [Evidence and Linux containment gap](evaluations/deployment-readiness-2026-10-26.md#chromium-startup-diagnostics-and-linux-workflow-preparation---10-november-2026).

Windows cancellation exit-wait correction (5 November 2026): Job Object zero accounting can precede descendant process exit. Retain synchronization handles from the bounded owned-job process list before termination; cleanup requires their signaled exit as well as zero job accounting, within the existing five-second stop budget. Close those handles with the job. [Correlated before/after evidence](evaluations/deployment-readiness-2026-10-26.md#cancellation-process-exit-correction---5-november-2026).

Chromium lifecycle correction (5 November 2026): each render retains its private temporary root and Playwright-generated unique profile. Node closes context/browser before emitting HTML; Python joins normal worker exit before returning. Cancellation sends a close request inside the existing five-second cleanup budget (at most one second for graceful exit), then still terminates/joins the owned tree before deleting files and releasing capacity. Linux resource monitoring remains active during graceful cleanup. Windows intermittent startup/lock failures are not declared resolved; see [the investigation](evaluations/deployment-readiness-2026-10-26.md#chromium-lifecycle-investigation---5-november-2026).

Batch 2 runtime update (2 November 2026): `scripts/start_production.py` starts one bounded Uvicorn process. Production lifespan validates configuration and actual offline parser/browser/OCR/model capabilities before starting background revalidation. `src/runtime/limits.py` supplies process-local admission/provider windows and fail-fast parser/browser/model gates; discovery and revalidation share fetcher resource gates. `src/runtime/processes.py` owns killable worker trees and private temporary files. The PDF worker runs the existing verifier and returns bounded evidence, including physical-page navigation; it cannot write the catalogue. Safe network fetching remains in the parent. Optional embedding workers read only provisioned model files.

`src/api/delivery.py` holds a separate gate across authenticated PDF fetch, hash validation and response sending, with deadline/disconnect cleanup. `/api/live` reports process liveness; `src/api/readiness.py` checks local cleanup health and cached, bounded Auth/catalogue access without returning provider details or user rows. Exa/Groq outages and temporary capacity saturation do not mark liveness failed. Docker/Render packaging is a candidate only: Linux resource fit, browser sandbox and deployment health remain unvalidated. See [Batch 2 evidence](evaluations/deployment-readiness-2026-10-26.md#batch-2-production-runtime-and-resource-controls). Earlier dated descriptions below are historical where superseded by this update.

PDF retrieval update (26 October): the fetcher scopes completed HTML/PDF bytes and duplicate-read locks to one search (eight entries, download cap plus 8 MiB; 32 lock keys). Reuse preserves redirect provenance and size budgets and does not skip verification. Connect/read limits are independent; the overall deadline includes lock wait and redirects. Delivery remains an independent fetch/hash check. See [measured evidence and limits](evaluations/pdf-retrieval-2026-10-26.md).

The first-search investigation introduced task-correlated monotonic stage summaries and payload-free HTTP timing across search, source, Auth and catalogue transports. Detailed task events remain bounded and owner scoped; aggregates continue beyond the 500-event detail limit. `TaskManager` records queue/history/cleanup separately from result completion. Request-local page inspections (eight/8 MiB) and permanent denials (32 destinations) supplement existing HTML reuse; they do not cross task boundaries or cache verified PDF delivery. No worker architecture, schema or production integration changed. See [operations](OPERATIONS.md) and [measured first-search findings](evaluations/first-search-2026-10-25.md).

The [module inventory](PROJECT_STRUCTURE.md) lists file responsibilities. This page shows runtime connections; [FLOW.md](FLOW.md) covers execution order.

```mermaid
flowchart LR
    UI["React workspace<br/>web/src/App.tsx, ReportCard.tsx"] --> API["FastAPI routes<br/>src/api/main.py"]
    UI --> AUTH["Supabase Auth<br/>web/src/api.ts"]
    API --> VALIDATE["Token validation<br/>src/api/auth.py"]
    VALIDATE --> AUTH
    API --> TASKS["Task manager<br/>src/api/tasks.py"]
    TASKS --> AGENT["Bounded agent<br/>src/agent/controller.py"]
    AGENT --> CAT["Exact/vector catalogue<br/>src/memory/catalogue.py"]
    AGENT --> EXA["Exa search<br/>src/tools/exa.py"]
    AGENT --> INSPECT["Official page inspector<br/>src/tools/inspector.py"]
    AGENT --> VERIFY["PDF verifier<br/>src/tools/verifier.py"]
    INSPECT --> FETCH["Safe public fetcher<br/>src/tools/fetcher.py"]
    VERIFY --> FETCH
    AGENT -. optional interpretation .-> GROQ["Groq<br/>src/models/groq.py"]
    AGENT -. optional metadata similarity .-> EMBED["Local embedding model<br/>src/models/embeddings.py"]
    CAT --> DB["Supabase PostgreSQL<br/>supabase/migrations/"]
    API --> PRIVATE["Private history/saves<br/>src/memory/personal.py"]
    PRIVATE --> DB
    API --> FEEDBACK["Feedback + revalidation<br/>src/memory/feedback.py, src/api/revalidation.py"]
    FEEDBACK --> DB
    FEEDBACK --> VERIFY
    API --> FETCH
    EXA --> WEB["Public provider and issuer sites"]
    FETCH --> WEB
```

`src/api/services.py` and `src/agent/factory.py` wire these components at lifespan startup. Configured shared records use Supabase; the unconfigured in-memory catalogue is not a public search mode. `src/api/app.py` exports the ASGI app. The CLI reuses the agent. Active HTTP tasks and recent unresolved outcomes live in one API process.

```mermaid
sequenceDiagram
    actor User
    participant UI as React UI
    participant API as FastAPI
    participant Auth as Supabase Auth
    participant Agent as Agent
    participant Cat as Catalogue
    participant Exa as Exa
    participant Source as Issuer source
    participant Verifier as PDF verifier
    User->>UI: Search with optional filters
    UI->>API: POST /api/search with bearer token
    API->>Auth: Validate token via /auth/v1/user
    Auth-->>API: User identity or auth failure
    API->>Agent: Queue bounded task
    Agent->>Cat: Resolve issuer, exact then optional semantic match
    alt Current matching verified report
        Cat-->>Agent: Report and evidence
    else Miss, stale latest, or failed revalidation
        Agent->>Exa: Bounded discovery queries
        Exa-->>Agent: Candidate URLs
        Agent->>Source: Inspect official page via safe fetcher
        Source-->>Agent: Identity and linked PDFs
        Agent->>Verifier: Verify candidate PDF and provenance
        Verifier->>Source: Safe bounded fetch and content inspection
        alt Complete report passes
            Verifier-->>Agent: Evidence, report metadata, SHA-256
            Agent->>Cat: Save verified report
        else Wrong type, incomplete, inaccessible, or budget reached
            Verifier-->>Agent: Rejection or source error
            Agent->>Agent: Try next allowed candidate or finish with specific status
        end
    end
    UI->>API: Poll GET /api/tasks/{task_id}
    API-->>UI: Owner-scoped result or status
    UI->>API: GET /api/reports/{report_id}/pdf?expected_sha256=…
    API->>Source: Safe refetch, compare SHA-256
    API-->>UI: Verified PDF bytes, revision conflict or source failure
```

Relevant failure paths: clarification or conflicting filters stop before discovery; missing Supabase blocks search; provider and source limits produce bounded statuses; stale fixed-period cache entries are reverified or quarantined; a latest result requires a complete recent discovery pass; a changed PDF fails delivery. `src/tools/document_identity.py`, `src/tools/financial_content.py`, `src/tools/report_evidence.py`, and `src/tools/ocr.py` contribute content and navigation evidence.
