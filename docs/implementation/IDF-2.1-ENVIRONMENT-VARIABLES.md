# Preview environment

| Destination | Setting | Classification and purpose |
|---|---|---|
| Vercel Preview | VITE_API_URL | Public exact API origin. Supplied target https://investor-doc-finder.onrender.com only after verifying the revision and CORS. No /api or trailing slash. |
| Vercel Preview | VITE_SUPABASE_URL | Public https://mvgadwejgnqxzalsnefm.supabase.co |
| Vercel Preview | VITE_SUPABASE_PUBLISHABLE_KEY | Public Supabase publishable key for that project |
| Vercel Preview | VITE_CLERK_PUBLISHABLE_KEY | Public Clerk development instance publishable key |
| Render preview | CLERK_ISSUER | Public exact Clerk HTTPS issuer with no path or trailing slash |
| Render preview | CLERK_AUDIENCE | Optional public expected audience. Leave empty for sessions without aud. |
| Render preview | CORS_ORIGINS | Public JSON array of exact browser origins including scheme. Also authorizes Clerk azp. |
| Render preview | SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY | Public values matching frontend |
| Render preview | SUPABASE_SECRET_KEY | Secret server-only catalogue and worker credential |
| Render preview | EXA_API_KEY, GROQ_API_KEY | Secret server-only discovery and interpretation credentials |
| Render preview | ENVIRONMENT, MODE, GROQ_MODEL | Non-secret. Use production validation, configured mode and approved model. |
| Render runtime | PORT, ENABLE_EMBEDDINGS, EMBEDDING_CACHE_DIR, TESSERACT_EXECUTABLE, TESSERACT_DATA_DIR | Non-secret host port and image-specific settings. Retain packaged defaults. |

No Clerk secret key is needed for JWKS verification. Never place a server key in Vite. Guarded builds read process variables only. Rebuild on public setting changes. Vercel project investor-doc-finder uses web, Vite, Node 24.x, npm ci --include=dev, npm run build:render and dist. Keep the SPA rewrite. Git deployment for this branch is disabled in web/vercel.json. Select the exact branch SHA for a manual Preview deployment. Never use --prod.
