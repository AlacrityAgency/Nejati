<#
.SYNOPSIS
  Safe Upgrade with Automatic Pre-Snapshot & Health-Gate Rollback (T9.2)
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"

Write-Host "[1/4] Taking pre-upgrade backup snapshot..." -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "backup.ps1") -DataRoot $DataRoot -BundleRoot $BundleRoot

Write-Host "[2/4] Loading new offline images (keeping previous tags)..." -ForegroundColor Cyan
$imgArchive = Join-Path $BundleRoot "payload\bim-portal-images-amd64.tar.zst"
if (Test-Path $imgArchive) {
    zstd -d -c $imgArchive | docker load
}

Write-Host "[3/4] Applying services & DB migrations..." -ForegroundColor Cyan
docker compose -f $composeFile --env-file $envFile up -d
docker compose -f $composeFile --env-file $envFile exec -T backend python3 /app/db/provision_projects.py --count 10

Write-Host "[4/4] Verifying /api/v1/health (60-90s window)..." -ForegroundColor Cyan
$healthy = $false
for ($i = 0; $i -lt 18; $i++) {
    Start-Sleep -Seconds 5
    try {
        $resp = Invoke-WebRequest -Uri "https://localhost/api/v1/health" -SkipCertificateCheck -TimeoutSec 5
        if ($resp.StatusCode -eq 200) {
            $healthy = $true
            break
        }
    } catch {}
}

if (-not $healthy) {
    Write-Warning "Health check failed! Triggering automatic rollback..."
    & (Join-Path $PSScriptRoot "rollback.ps1") -DataRoot $DataRoot -BundleRoot $BundleRoot
    exit 1
}
Write-Host "Upgrade succeeded and verified healthy." -ForegroundColor Green
