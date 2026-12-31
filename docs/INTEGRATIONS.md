# Integration decisions

[IDF 2.1 status](IDF-2.1-STATUS.md) · [Configuration](README.md#environment-variables) · [Staging](RENDER.md)

Production startup requires both provider keys even when a deterministic search can skip model calls. Configured database access starts the revalidation worker. The browser receives only public project settings and the API origin. Require staging-only credentials and explicit worker authorization. The image provisions the model at build time and searches use its local cache.

Official documentation was checked during implementation on 14 October 2026. Runtime integrations use validated HTTP payloads, not invented SDK methods. Installed dependency compatibility is recorded in `uv.lock` and `web/package-lock.json`.

## Providers and trust

- [Groq supported models](https://console.groq.com/docs/models) lists current model IDs. IDF defaults to `openai/gpt-oss-20b`; the [deprecation notice](https://console.groq.com/docs/deprecations) retires Llama 3.3 for free/developer accounts from August 2026. Interpretation and optional action ranking use JSON responses with application-side schema validation. A model cannot certify provenance or execute an arbitrary tool/URL. The concrete configuration and request format are in `src/config/settings.py` and `src/models/groq.py`.
- [Exa Search API](https://exa.ai/docs/reference/search) provides discovery at `POST /search`, with `type: auto` and bounded page contents. Search results are candidates, not verified reports. Published/uploaded timestamps are never report years.
- [Supabase API keys](https://supabase.com/docs/guides/api/api-keys), [Auth user validation](https://supabase.com/docs/reference/javascript/auth-getuser), and [row level security](https://supabase.com/docs/guides/database/postgres/row-level-security) inform the server and browser integrations. A user JWT is forwarded for personal data operations; shared catalogue writes use server credentials. New secret/publishable keys belong in `apikey`, while bearer authorization contains a real user JWT. Legacy JWT keys remain compatible.
- [pgvector on Supabase](https://supabase.com/docs/guides/database/extensions/pgvector) provides 384-dimensional metadata candidate search. Exact company/type/period/language checks still gate every return. IDF-prefixed objects avoid modifying unrelated application data.

## Embeddings

Use [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), model version 1.5, 384 dimensions, through pinned FastEmbed 0.9.1 and ONNX Runtime. It runs on CPU independently of Groq and embeds public report metadata only. Install the `embeddings` extra to enable it. Initial model download needs network access and a writable local model cache; weights are approximately 67 MB, and runtime memory can reach several hundred MB. A GPU is not required. Pinning the Python environment does not make remote model mirrors immutable; keep the downloaded model cache for reproducibility.

The model is English-focused, so other-language requests retain exact metadata matching and may get weaker semantic suggestions. Similarity is not evidence for company identity or a reporting period. If wording does not resolve an exact company, semantic metadata retrieval can offer company clarification choices; the user confirms a canonical identity before exact metadata determines whether a report can be returned. An unavailable embedding model must not prevent a valid exact match or deterministic discovery.

## Freshness and coordination

Fixed-period results expire after a configurable interval (default seven days). Stale PDFs and official source links are reverified before reuse. Latest queries require a recent completed discovery pass (default six hours); the newest candidate found during an incomplete pass is not labeled latest. A change to PDF bytes at delivery fails safely and requires re-verification.

Equivalent queries coalesce using normalized company and requested metadata in process. PostgreSQL leases coordinate workers using hashed metadata keys, never raw user queries. Expiring leases permit crash recovery. Failed provider calls do not create negative catalogue records.

## Limitations to retain visibly

Company discovery can use inspected publisher identity and investor navigation even when an official domain differs from the issuer name. Supported filing authorities and inspected issuer links are other provenance paths. Website identity checks are heuristics, not a substitute for a curated legal-entity registry. The broker can inspect JavaScript listings and bounded OCR can recover some damaged text. Inaccessible sources, incomplete statements and uncertain periods remain unresolved. The verification report identifies which live paths were actually exercised.
