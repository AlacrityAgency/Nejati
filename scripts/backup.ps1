<#
.SYNOPSIS
  Logical Full Backup (PostgreSQL all schemas + .env + manifest SHA256) (T9.3)
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$outDir = Join-Path $DataRoot "Backups\$ts"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"
$dumpFile = Join-Path $outDir "bim_portal_all.sql.gz"

docker compose -f $composeFile --env-file $envFile exec -T postgres pg_dumpall -U bim_admin | gzip > $dumpFile
Copy-Item $envFile (Join-Path $outDir ".env.backup")

$hash = (Get-FileHash -Path $dumpFile -Algorithm SHA256).Hash
@{
    timestamp = $ts
    dump_file = "bim_portal_all.sql.gz"
    sha256 = $hash
} | ConvertTo-Json | Set-Content -Path (Join-Path $outDir "manifest.json") -Encoding UTF8

Write-Host "Backup completed: $outDir" -ForegroundColor Green
