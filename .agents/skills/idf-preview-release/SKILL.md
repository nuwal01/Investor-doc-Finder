---
name: idf-preview-release
description: Qualify or troubleshoot the existing IDF 2.1 Vercel preview, Clerk sessions, Supabase ownership and Render API without changing production.
---

# IDF preview release

Read AGENTS.md and docs/IDF-2.1-STATUS.md. Record branch, SHA and dirty files. Check the Vercel project, preview alias, Render source revision and worker destination before deployment.

1. Follow docs/implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md. Verify issuer, role, session, authorized origin and owner RPC. Keep the Clerk token on personal requests. Compare two accounts in both directions and deny anonymous reads. Never map accounts by email or grant browser access to private tables.
2. Run the repository checks in AGENTS.md. Compare health, readiness, OPTIONS and actual POST independently. A missing allow-origin header on a 200 blocks browsers. Check the exact origin in both Render CORS and the database configuration. After a cold start retry diagnostics only. Poll an existing task instead of repeating a submission.
3. Build from web with all four public inputs. Check for SPA HTML in API responses and stale build settings. Submit RR Kabel 2022, inspect issuer, period and evidence, compare all PDF hashes, save, reload, check history, switch users and sign out.
4. Record deployment ID, SHA, actual results, skipped checks and rollback decision in docs/evaluations/IDF-2.1-PREVIEW-ACCEPTANCE.md. Keep tokens, personal data and callback URLs out of evidence. Stop before production changes.
