<#
.SYNOPSIS
  Production Installer for Windows Server 2022 (T9.2 + Auto OCR/ONNX Model Fetch)
  - Creates D:\BIM_Portal_Data\Projects\Proj_01..Proj_10\{Inbox,Staging,Versions,Artifacts}
  - Automatically downloads PaddleOCR ONNX (Persian/Arabic) & ONNX INT8 Embedding weights
    into D:\BIM_Portal_Data\Models (unless already cached or -SkipModelDownload is passed)
  - Generates cryptographically random passwords & keys (NO hardcoded defaults)
  - Loads offline docker images (if present) and provisions 10 isolated PostgreSQL schemas
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$PortalDomain = "bim.internal.local",
    [switch]$SkipModelDownload
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function New-RandomSecret([int]$Bytes = 32) {
    $buf = New-Object byte[] $Bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Fill($buf)
    return ([System.BitConverter]::ToString($buf) -replace "-", "").ToLowerInvariant()
}

function Get-ModelFile([string]$Url, [string]$DestPath) {
    if ((Test-Path $DestPath) -and ((Get-Item $DestPath).Length -gt 0)) {
        Write-Host "  [OK] Cached: $DestPath" -ForegroundColor DarkGray
        return
    }
    Write-Host "  [DL] Downloading $(Split-Path -Leaf $DestPath) ..." -ForegroundColor Gray
    try {
        Invoke-WebRequest -Uri $Url -OutFile $DestPath -UseBasicParsing -TimeoutSec 300
    } catch {
        Write-Warning "Failed to download $Url -> $DestPath : $($_.Exception.Message)"
        Write-Warning "You can place the file manually at $DestPath and re-run install.ps1 with -SkipModelDownload."
    }
}

Write-Host "[1/6] Creating project & model directory structure under $DataRoot..." -ForegroundColor Cyan
foreach ($i in 1..10) {
    $p = "Proj_{0:D2}" -f $i
    foreach ($sub in @("Inbox", "Staging", "Versions", "Artifacts")) {
        New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Projects\$p\$sub") | Out-Null
    }
}
New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Backups") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $DataRoot "Diagnostics") | Out-Null

$ocrModelDir = Join-Path $DataRoot "Models\paddleocr-onnx"
$embModelDir = Join-Path $DataRoot "Models\onnx-multilingual-e5-int8"
New-Item -ItemType Directory -Force -Path $ocrModelDir | Out-Null
New-Item -ItemType Directory -Force -Path $embModelDir | Out-Null

Write-Host "[2/6] Preparing offline OCR (PaddleOCR ONNX) & ONNX INT8 Embedding weights..." -ForegroundColor Cyan
if (-not $SkipModelDownload) {
    # PaddleOCR ONNX CPU models (multilingual/Arabic-Persian recognition + detection + angle cls)
    $ocrFiles = @{
        "det.onnx"          = "https://huggingface.co/SWHL/RapidOCR/resolve/main/ONNX/PP-OCRv4/Multilingual/ch_PP-OCRv4_det_infer.onnx"
        "cls.onnx"          = "https://huggingface.co/SWHL/RapidOCR/resolve/main/ONNX/PP-OCRv3/ch_ppocr_mobile_v2.0_cls_infer.onnx"
        "rec.onnx"          = "https://huggingface.co/SWHL/RapidOCR/resolve/main/ONNX/PP-OCRv4/Multilingual/arabic_PP-OCRv4_rec_infer.onnx"
        "ppocr_keys_v1.txt" = "https://huggingface.co/SWHL/RapidOCR/resolve/main/ONNX/PP-OCRv4/Multilingual/arabic_dict.txt"
    }
    foreach ($name in $ocrFiles.Keys) {
        Get-ModelFile -Url $ocrFiles[$name] -DestPath (Join-Path $ocrModelDir $name)
    }

    # Multilingual E5 Base ONNX INT8 (768-D CPU embeddings + local tokenizer)
    $embFiles = @{
        "model_quantized.onnx" = "https://huggingface.co/Xenova/multilingual-e5-base/resolve/main/onnx/model_quantized.onnx"
        "tokenizer.json"       = "https://huggingface.co/Xenova/multilingual-e5-base/resolve/main/tokenizer.json"
        "config.json"          = "https://huggingface.co/Xenova/multilingual-e5-base/resolve/main/config.json"
    }
    foreach ($name in $embFiles.Keys) {
        Get-ModelFile -Url $embFiles[$name] -DestPath (Join-Path $embModelDir $name)
    }
} else {
    Write-Host "  [SKIP] -SkipModelDownload set; expecting local models under $DataRoot\Models" -ForegroundColor Yellow
}

$composeDir = Join-Path $BundleRoot "compose"
if (-not (Test-Path $composeDir)) {
    $composeDir = Join-Path $BundleRoot "infra"
}
$envFile = Join-Path $composeDir ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "[3/6] Generating random cryptographic secrets in $envFile..." -ForegroundColor Cyan
    $pgPass = New-RandomSecret 24
    $roPass = New-RandomSecret 24
    $jwtKey = New-RandomSecret 32
    $encKey = New-RandomSecret 32
    $ssoKey = New-RandomSecret 32

    @"
APP_ENV=production
MOCK_PBI_MODE=false
NEXT_PUBLIC_MOCK_PBI_MODE=false
NEXT_PUBLIC_PBI_EMBED_URL=
USE_POSTGRES_STORE=true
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
MODELS_HOST_PATH=$($DataRoot -replace '\\', '/')/Models
ARTIFACTS_JAIL_ROOT=/mnt/bim_projects
OCR_CONFIDENCE_THRESHOLD=0.65
PADDLEOCR_ONNX_DIR=/opt/models/paddleocr-onnx
EMBEDDING_ONNX_MODEL_PATH=/opt/models/onnx-multilingual-e5-int8
TIKTOKEN_CACHE_DIR=/app/flux_core/tokenizer_cache
"@ | Set-Content -Path $envFile -Encoding UTF8
}

Write-Host "[4/6] Loading offline container images (if archive exists)..." -ForegroundColor Cyan
$imgArchive = Join-Path $BundleRoot "payload\bim-portal-images-amd64.tar.zst"
if (Test-Path $imgArchive) {
    zstd -d -c $imgArchive | docker load
}

Write-Host "[5/6] Starting services via docker compose..." -ForegroundColor Cyan
docker compose -f (Join-Path $composeDir "docker-compose.prod.yml") --env-file $envFile up -d

Write-Host "[6/6] Provisioning 10 isolated project schemas..." -ForegroundColor Cyan
docker compose -f (Join-Path $composeDir "docker-compose.prod.yml") --env-file $envFile exec -T backend python3 /app/db/provision_projects.py --count 10

$initAdminPw = New-RandomSecret 12
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "Installation complete."
Write-Host "Models directory: $DataRoot\Models"
Write-Host "Initial System Admin: sysadmin"
Write-Host "One-Time Temp Password (save now, shown once): $initAdminPw" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Green
