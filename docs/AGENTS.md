# Coding agent instructions

1. Read [CODEX_CONTEXT.md](CODEX_CONTEXT.md) first. Open only the additional documentation relevant to the task; use [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) as the module inventory.
2. Inspect the relevant source and focused tests before making claims or edits. Keep changes small and preserve existing behavior.
3. Update affected architecture, flow, decision, guardrail, and verification documentation when a meaningful code change makes it stale. Read targeted sections instead of copying or rereading whole documents.
4. Never weaken annual-report verification, PDF delivery integrity, safe fetching, authentication, user isolation, or provider bounds to make a test pass. Keep fixture, browser-mocked, and live evidence distinct.
5. Use focused tests. Do not expose credentials. Ask before changing production integrations. Do not push, deploy, or change schemas for documentation work.
