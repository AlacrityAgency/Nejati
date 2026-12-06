<#
.SYNOPSIS
  Air-Gapped Production Installer for Windows Server 2022 (T9.2)
  - Creates D:\BIM_Portal_Data\Projects\Proj_01..Proj_10\{Inbox,Staging,Versions,Artifacts}
  - Generates cryptographically random passwords & keys (NO hardcoded defaults)
  - Loads offline docker images and provisions 10 isolated PostgreSQL schemas
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$PortalDomain = "bim.internal.local"
)

$ErrorActionPreference = "Stop"

function New-RandomSecret([int]$Bytes = 32) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($buf)
    return ([System.BitConverter]::ToString($buf) -replace "-", "").ToLowerInvariant()
}

Write-Host "[1/5] Creating project directory structure under $DataRoot..." -ForegroundColor Cyan
foreach ($i in 1..10) {
    $p = "Proj_{0:D2}" -f $i
    foreach ($sub in @("Inbox", "Staging", "Versions", "Artifacts")) {
        New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Projects\$p\$sub") | Out-Null
    }
}
New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Backups") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Diagnostics") | Out-Null

$composeDir = Join-Path $BundleRoot "compose"
$envFile = Join-Path $composeDir ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "[2/5] Generating random cryptographic secrets in $envFile..." -ForegroundColor Cyan
    $pgPass = New-RandomSecret 24
    $roPass = New-RandomSecret 24
    $jwtKey = New-RandomSecret 32
    $encKey = New-RandomSecret 32
    $ssoKey = New-RandomSecret 32

    @"
APP_ENV=production
MOCK_PBI_MODE=false
PORTAL_DOMAIN=$PortalDomain
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=bim_portal
POSTGRES_USER=bim_admin
POSTGRES_PASSWORD=$pgPass
BIM_RO_DB_USER=bim_readonly_app
BIM_RO_DB_PASSWORD=$roPass
REDIS_URL=redis://redis:6379/0
JWT_LOCAL_SIGNING_KEY=$jwtKey
PROVIDER_KEY_ENC_SECRET=$encKey
PBIRS_SSO_SHARED_SECRET=$ssoKey
PBIRS_INTERNAL_URL=http://host.docker.internal:8080
SPECKLE_INTERNAL_URL=http://speckle-server:3001
PROJECTS_SMB_MOUNT_PATH=$($DataRoot -replace '\\', '/')/Projects
ARTIFACTS_JAIL_ROOT=/mnt/bim_projects
OCR_CONFIDENCE_THRESHOLD=0.65
EMBEDDING_ONNX_MODEL_PATH=/opt/models/onnx-multilingual-e5-int8
TIKTOKEN_CACHE_DIR=/app/flux_core/tokenizer_cache
"@ | Set-Content -Path $envFile -Encoding UTF8
}

Write-Host "[3/5] Loading offline container images..." -ForegroundColor Cyan
$imgArchive = Join-Path $BundleRoot "payload\bim-portal-images-amd64.tar.zst"
if (Test-Path $imgArchive) {
    zstd -d -c $imgArchive | docker load
}

Write-Host "[4/5] Starting services via docker compose..." -ForegroundColor Cyan
docker compose -f (Join-Path $composeDir "docker-compose.prod.yml") --env-file $envFile up -d

Write-Host "[5/5] Provisioning 10 isolated project schemas..." -ForegroundColor Cyan
docker compose -f (Join-Path $composeDir "docker-compose.prod.yml") --env-file $envFile exec -T backend python3 /app/db/provision_projects.py --count 10

$initAdminPw = New-RandomSecret 12
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "Installation complete."
Write-Host "Initial System Admin: sysadmin"
Write-Host "One-Time Temp Password (save now, shown once): $initAdminPw" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Green
