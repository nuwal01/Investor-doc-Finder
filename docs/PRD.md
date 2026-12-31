# Product requirements

> **2.1 preview update.** [Clerk session and database flow](architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

IDF 2.1 supports one issuer and reporting period per request. The requirements below define acceptance criteria. See [release status](IDF-2.1-STATUS.md) for the environments in which they have been exercised and [API behavior](API.md) for request and error handling.

## International discovery diagnostics — 25 October 2026

Prefer established issuer sources and their document links while retaining bounded fallback discovery. An official page without report downloads may trigger one early existing alternate query; a landing page is never a successful PDF. An actual Annual Financial Statements cover can qualify only with the same complete statements, substantive notes, independent audit, governance, issuer, period, language, provenance and explicit-filter checks. Combined audits must keep consolidated and standalone statement sets distinct.

Default progress groups stages and freezes elapsed time on completion; attempt details remain opt-in. Preserve a downloaded PDF's specific verification failure when another source is unavailable. Task diagnostics must be bounded, owner scoped and free of credentials, raw exceptions and model reasoning. See [the measured evaluation](evaluations/international-2026-10-25.md) for supported cases and unresolved limitations.

## Implemented report controls — 23 October 2026

Verified reports expose five financial destinations derived from actual statement, notes and audit content. Physical PDF pages, printed labels, spreads and statement basis remain distinct; unknown destinations/ranges are not invented. Evidence panels render stored verification facts and safe original links, without private traces or generated explanations.

Optional country (issuer incorporation/domicile), language, reporting period and basis constraints merge with the natural-language request. Explicit conflicts require correction and filters survive clarification. Cache and fresh discovery must honor explicit constraints. Country evidence currently uses conservative English issuer declarations; unsupported declarations fail closed.

Authenticated users may submit bounded plain-text feedback and read only their own submissions. Complaints enqueue durable deduplicated jobs; only trusted revalidation may correct/quarantine reports, preserving IDs/history/saves. Worker execution/retries and review cooldowns are bounded. Source unavailability remains distinct from invalid content. Delivered-email acceptance is a separate pending requirement.

## Purpose and scope

A simplified, AI-powered tool to find investor relations reports using natural language. The first release supports annual reports, one company and one reporting period per task. Official, verified PDFs are the only successful results. No investment recommendations, filings synthesis, or unofficial document mirrors.

## Journeys

1. A visitor sees the responsive search workspace and examples, then signs up or signs in with email/password. Password recovery and sign-out are available.
2. An authenticated user requests an annual report. The agent extracts company, period, type, and language, asks a concise clarification when needed, checks shared memory, and discovers and verifies candidates within limits.
3. The result shows company, reporting period, language, official provenance, verification time, preview, open, download, and save controls.
4. The user revisits private history and saved reports and removes personal entries.

## Verification contract

Success requires evidence for company identity, annual report type, reporting period, language, official origin, statement basis, and real parseable PDF bytes. Require coherent annual balance sheet, income and cash-flow tables with figures, substantive notes and independent audit evidence. A full Universal Registration Document can qualify under the same checks. Sustainability reports and interim extracts fail. An official company page can establish provenance for an external PDF. Upload dates and URL suffixes do not establish report period or document validity. Retrieved content is untrusted data, never executable agent instructions. The RR Kabel 2022 case must resolve to FY 2021–2022 through live discovery; its reference URL must not be seeded into the catalogue.

## Agent and memory

An explicit bounded loop chooses from validated search, inspect, fetch, and reformulation actions. Track request interpretation, candidates, actions, verification, usage, and final status. Reject duplicate actions, recover from bad candidates, and bound steps, calls, retries, wall time, and bytes. Clear requests use deterministic interpretation; Groq assists only where useful. Exact catalogue lookup precedes vector candidate retrieval, and exact metadata gates reuse. Shared catalogue records contain no personal query text. Deduplicate concurrent equivalent requests. Provider failures are retryable and never become permanent negative cache entries.

## Privacy and access

Supabase email/password Auth; protected API requests validate tokens server-side. Shared company/report data is readable by authenticated users and writable only by trusted backend operations. History and saved reports are owner-only under RLS and backend authorization. Secrets stay server-side. New migrations affect only IDF-owned objects. Raw query text is owner-scoped in active tasks and private history. Interpretation and discovery can send request content to providers. Exclude personal queries from shared records and logs. Authenticated PDF delivery accepts report IDs, validates network destinations and redirects, blocks private networks, limits downloads, and uses safe filenames.

## Errors and accessibility

Distinct outcomes: clarification, not found, could not verify, source unavailable, provider limit, configuration unavailable, execution limit, and PDF download failure. Errors give a useful next step without leaking provider secrets or reasoning. Use labeled inputs, keyboard controls, visible focus, live progress, accessible dialogs, responsive layout, and reduced-motion support.

## Acceptance

Require identical verified bytes across Preview, Open and Download. A changed revision must fail safely. Recheck the following against the approved staging target.

- Signup, login, recovery, logout, history, and saved lists work with configured Supabase.
- Several real company searches and the RR Kabel reference pass live discovery and full verification.
- Wrong company, period, language, counterfeit PDF, and unofficial sources are rejected.
- Ambiguity triggers clarification; rejected candidates allow recovery; limits stop the loop.
- Equivalent requests share a report; fresh cache hits avoid Exa; concurrent requests coalesce.
- Two accounts cannot read or modify each other's private records.
- Desktop/mobile preview, open, download, save, and error states are verified in a browser.
- Fixture, browser-mocked, and live checks are reported separately. Missing credentials leave live checks explicitly unverified.
