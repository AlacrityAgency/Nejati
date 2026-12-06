<#
.SYNOPSIS
  Disaster Recovery Restore with SHA-256 Verification (T9.3)
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupDir,
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$manifest = Get-Content (Join-Path $BackupDir "manifest.json") | ConvertFrom-Json
$dumpFile = Join-Path $BackupDir $manifest.dump_file
$actualHash = (Get-FileHash -Path $dumpFile -Algorithm SHA256).Hash
if ($actualHash -ne $manifest.sha256) {
    throw "SHA-256 checksum mismatch for $dumpFile!"
}

$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"
gzip -dc $dumpFile | docker compose -f $composeFile --env-file $envFile exec -T postgres psql -U bim_admin -d bim_portal
Write-Host "Restore completed and verified." -ForegroundColor Green
