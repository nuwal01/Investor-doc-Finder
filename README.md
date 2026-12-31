# Investor Document Finder 2.1

IDF finds official annual financial reports for a company and reporting period. A request such as `RR Kabel 2022 annual report` starts a bounded search. The application checks issuer, reporting period, language, statement scope, financial tables, notes, audit and provenance before offering Preview, Open and Download.

**Preview acceptance is blocked.** The supplied preview loads but Render rejects its browser origin. Clerk support and a reversible ownership migration are prepared on the qualification branch. [Tests and remaining actions](docs/evaluations/IDF-2.1-PREVIEW-ACCEPTANCE.md) · [Release status](docs/IDF-2.1-STATUS.md)

## Start here

- [Install and run locally](docs/README.md) · [API contract](docs/API.md) · [Database and access](supabase/README.md)
- [Product requirements](docs/PRD.md) · [Architecture](docs/ARCHITECTURE.md) · [Project structure](docs/PROJECT_STRUCTURE.md) · [Request flows](docs/FLOW.md)
- [Security and privacy](docs/GUARDRAILS.md) · [Integrations](docs/INTEGRATIONS.md) · [Verification history](docs/VERIFICATION.md)
- [Render staging](docs/RENDER.md) · [Operations and recovery](docs/OPERATIONS.md) · [Open work](docs/TODO.md) · [Changelog](docs/CHANGELOG.md)

Use an isolated checkout for local testing. A configured API can write revalidation jobs and catalogue evidence at startup. Keep private settings out of Git and browser builds. The legacy Render service was last recorded with automatic deployments from `main`. Keep staging changes on a separate reviewed branch or repository and verify the destination before pushing.
