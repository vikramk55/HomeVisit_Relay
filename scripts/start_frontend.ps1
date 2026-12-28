$ErrorActionPreference = "Stop"
Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")
npm ci
if ($LASTEXITCODE) { exit $LASTEXITCODE }
npm run dev
