# IDF 2.1 HTTP API

> **2.1 preview update.** [Clerk session and database flow](architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

The FastAPI app exports `src.api.app:app`. Local interactive documentation is at `http://127.0.0.1:8000/docs`. The browser adds `/api` to the configured origin. The three diagnostics below are public. Other routes require an active registered user's Supabase bearer token. The server validates the token through Auth on each protected request. [Routes](../src/api/main.py) · [Authentication](../src/api/auth.py)

## Health and lifecycle

| Request | Meaning |
| --- | --- |
| `GET /api/live` | Process responds with `alive`. No dependency probe. |
| `GET /api/health` | Returns mode, status and configuration booleans. Values can be absent even with HTTP 200. |
| `GET /api/ready` | HTTP 200 `ready` or 503 `not_ready` with no-store. Checks lifecycle, local capacity health and bounded cached Auth/catalogue reads in configured mode. Default timeout 2 seconds, cache 15 seconds. |

## Search and polling

Submit `POST /api/search` with JSON such as

```json
{"query":"RR Kabel 2022 annual report","filters":{"language":"en","financial_scope":"consolidated"}}
```

Submit 2–1000 characters. The trimmed query must contain at least two characters. Optional filters are `country` (two uppercase letters), `language` (two lowercase letters), `period_end_year`, `period_start_year` (requires the consecutive end year) and `financial_scope` (`prefer_consolidated`, `consolidated` or `standalone`). `bypass_report_cache` requests fresh discovery. Verification still applies. [Models](../src/agent/state.py)

1. HTTP 202 returns the task with `id`. Poll `GET /api/tasks/{task_id}` while `pending` or `running`. A lost polling response calls for checking the same ID. Reposting can spend provider credits.
2. For `clarification`, submit `POST /api/tasks/{task_id}/clarify` with `answer` and optional replacement filters. Poll the returned task ID. A task in another state yields 409.
3. Only `completed` with a verified report gives a PDF result. Other outcomes include `not_found`, `could_not_verify`, `source_unavailable`, `provider_limit`, `limit_reached`, `configuration_error` and `failed`. Expired, restarted or other-owner tasks return 404.

## Report and account routes

| Request | Behavior |
| --- | --- |
| `GET /api/reports/{report_id}/pdf` | A verified UUID selects the catalogue source. `download=true` requests attachment disposition. Preview and Open use inline delivery. The UI sends `expected_sha256` as 64 lowercase hexadecimal characters. |
| `GET /api/reports/{report_id}/issues` | Returns the caller's submissions. |
| `POST /api/reports/{report_id}/issues` | Accepts an allowed `category` and optional plain-text `comment` up to 2,000 characters. Returns 201. Review runs separately. |
| `GET /api/history` and `DELETE /api/history/{history_id}` | Read or remove an owned history record. Deletion also discards the matching local task. |
| `GET /api/saved` and `PUT` or `DELETE /api/saved/{report_id}` | List, save or remove the caller's saved references. Successful mutations return 204. |

Delivery checks current verification, quarantine and invalidation. A stale displayed revision or invalidated report yields 409. A failed fetch or changed PDF yields 502. Only a confirmed mismatch triggers conditional invalidation of that revision. The API sends `application/pdf` with `private, no-store` and the client independently compares the signature and digest before displaying bytes. [Delivery handler](../src/api/delivery.py) · [Client checks](../web/src/ReportCard.tsx)

Treat 401 as an authentication failure, 413 as an oversized request, 422 as invalid input, 429 as rate or capacity pressure and 503 as temporary unavailability. Correlate failures using the search ID. Keep tokens, callback URLs, queries and response bodies out of logs. [Operations](OPERATIONS.md)
