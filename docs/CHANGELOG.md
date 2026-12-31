# IDF 2.1 changelog

31 December documentation review reconciled release identity, native Linux OCR, Chromium qualification and the Vercel, Render and shared Supabase staging plan.


## 28 December 2026 — Documentation and staging preparation

- Added the [repository entry point](../README.md), [authoritative status](IDF-2.1-STATUS.md) and [HTTP API reference](API.md). Reconciled the 23 December local checks with earlier evidence. Marked historical evaluations with links to the current gates.
- Updated requirements, architecture, request flows, module inventory, integrations and guardrails to cover report revisions, byte integrity, worker startup and privacy boundaries.
- Corrected setup and troubleshooting guidance, the five-file database inventory, hosted approval boundaries, backup rehearsal scope and the Render runbook. Updated the active checklist, decisions, verification record and agent context.
- Documented the current GitHub workflow, legacy auto-deploy risk and seven line-ending differences between Git and the release archive. Clarified backend and browser environment templates, staging origins and opt-in test defaults. Added ignore rules for root validation evidence and the exported production image.
- Recorded the unresolved Pillow advisory. Application code, dependency pins, migrations, Docker and CI behavior are outside this documentation change.

## 23 December 2026 — Local candidate verification

The exact Windows candidate passed the [recorded local checks](VERIFICATION.md#candidate-evidence). External Linux and hosted acceptance remain open. See [earlier decisions](DECISIONS.md) and [verification history](VERIFICATION.md) for preceding implementation and investigation records.
