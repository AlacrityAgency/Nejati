<#
.SYNOPSIS
  Automatic/Manual Rollback to Previous Healthy State (T9.2)
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"

Write-Host "Rolling back containers and restoring latest backup..." -ForegroundColor Yellow
$backupsDir = Join-Path $DataRoot "Backups"
$latest = Get-ChildItem -Path $backupsDir -Directory | Sort-Object Name -Descending | Select-Object -First 1
if ($latest) {
    & (Join-Path $PSScriptRoot "restore.ps1") -BackupDir $latest.FullName -BundleRoot $BundleRoot
} else {
    docker compose -f $composeFile --env-file $envFile restart
}
