# Local acceptance adapter for the relocated Windows checkout; never loads secrets.
param([Parameter(Mandatory=$true)][string]$Check)
$ErrorActionPreference = 'Stop'
$python = (Resolve-Path '.local/readiness-python/Scripts/python.exe').Path
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path '.local/readiness-browsers').Path
$env:IDF_ACCEPTANCE_PYTHON = $python
$env:PYTHONPATH = (Resolve-Path '.venv/Lib/site-packages').Path + ';' + (Get-Location).Path
$env:IDF_RUN_LIVE_TESTS = '0'
$env:IDF_RUN_LIVE_AUTH = '0'
$env:IDF_BROWSER_RUNTIME_TESTS = '1'
$env:EXA_API_KEY = ''
$env:GROQ_API_KEY = ''
$env:VITE_API_URL = 'http://127.0.0.1:8015'
$env:VITE_SUPABASE_URL = 'https://idf-fixture.supabase.co'
$env:VITE_SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_browser_fixture'
switch ($Check) {
  'backend' { & $python -m pytest -q -rs --tb=short }
  'inventory' { & $python -m scripts.check_batch4_inventory }
  'load' { & $python -m scripts.check_batch4_load }
  'workers' { & $python -m scripts.check_batch4_workers }
  'runtime' { & $python -m scripts.check_production_runtime --embeddings }
  'documents' { & $python -m scripts.check_batch4_documents }
  'frontend' { & node scripts/check_batch4_frontend.mjs }
  'browser' {
    $env:VITE_API_URL = ''
    & node web/node_modules/playwright/cli.js test --config web/playwright.config.ts
  }
  'ruff' { & .venv/Scripts/ruff.exe check src tests scripts }
  'build' {
    & node web/node_modules/typescript/bin/tsc -b web
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & node web/node_modules/vite/bin/vite.js build web --config web/vite.acceptance.config.ts
  }
  default { throw 'Unknown local check' }
}
exit $LASTEXITCODE
