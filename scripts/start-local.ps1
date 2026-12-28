$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $projectRoot '.local'
New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null

function Get-Listener([int]$Port) {
    Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue
}

function Wait-Endpoint([string]$Url) {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try { return Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 }
        catch { Start-Sleep -Milliseconds 500 }
    }
    throw "Unable to reach $Url. Check the server logs in $runtimeDir."
}

$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$vite = Join-Path $projectRoot 'web/node_modules/vite/bin/vite.js'
if (!(Test-Path -LiteralPath $python)) { throw 'Run uv sync --frozen --group dev --extra embeddings first.' }
if (!(Test-Path -LiteralPath $vite)) { throw 'Run npm --prefix web ci first.' }

if (Get-Listener 8000) {
    $health = (Wait-Endpoint 'http://127.0.0.1:8000/api/health').Content | ConvertFrom-Json
    if ($health.status -ne 'ok' -or $null -eq $health.configured) { throw 'Port 8000 is occupied by another application.' }
} else {
    $apiProcess = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','src.api.app:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeDir 'api.stdout.log') -RedirectStandardError (Join-Path $runtimeDir 'api.stderr.log')
    $apiProcess.Id | Set-Content -LiteralPath (Join-Path $runtimeDir 'api.pid')
    $null = Wait-Endpoint 'http://127.0.0.1:8000/api/health'
}

if (Get-Listener 5173) {
    $page = Wait-Endpoint 'http://127.0.0.1:5173'
    if ($page.Content -notmatch 'Investor Doc Finder') { throw 'Port 5173 is occupied by another application.' }
} else {
    $node = (Get-Command node -ErrorAction Stop).Source
    $webProcess = Start-Process -FilePath $node -ArgumentList 'node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5173','--strictPort' -WorkingDirectory (Join-Path $projectRoot 'web') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeDir 'web.stdout.log') -RedirectStandardError (Join-Path $runtimeDir 'web.stderr.log')
    $webProcess.Id | Set-Content -LiteralPath (Join-Path $runtimeDir 'web.pid')
    $null = Wait-Endpoint 'http://127.0.0.1:5173'
}

$proxyHealth = (Wait-Endpoint 'http://127.0.0.1:5173/api/health').Content | ConvertFrom-Json
if ($proxyHealth.status -ne 'ok') { throw 'The frontend proxy could not reach the API.' }
Write-Output 'Website: http://127.0.0.1:5173/'
Write-Output 'API health: http://127.0.0.1:8000/api/health'
Write-Output "Background server logs: $runtimeDir"
