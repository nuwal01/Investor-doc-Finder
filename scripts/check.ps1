$ErrorActionPreference = 'Stop'
$idfRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $idfRoot
try {
    & '.venv/Scripts/python.exe' -m ruff check src tests scripts
    if ($LASTEXITCODE -ne 0) { throw 'Python static checks failed.' }
    & '.venv/Scripts/python.exe' -m pytest -m 'not live and not live_auth' -q
    if ($LASTEXITCODE -ne 0) { throw 'Python tests failed.' }
    npm --prefix tests/db test
    if ($LASTEXITCODE -ne 0) { throw 'Database policy tests failed.' }
    npm --prefix web run build
    if ($LASTEXITCODE -ne 0) { throw 'Web build failed.' }
    npm --prefix web test
    if ($LASTEXITCODE -ne 0) { throw 'Browser tests failed.' }
} finally {
    Pop-Location
}
