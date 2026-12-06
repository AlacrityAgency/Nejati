<#
.SYNOPSIS
  Two-Mode Safe Uninstaller (T9.3)
  - Default (-Mode KeepData): stops/removes containers & images, preserves D:\BIM_Portal_Data
  - Purge (-Mode PurgeAll): requires interactive typing of exact 'DELETE' and offers backup first
#>
[CmdletBinding()]
param(
    [ValidateSet("KeepData", "PurgeAll")]
    [string]$Mode = "KeepData",
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"

if ($Mode -eq "PurgeAll") {
    $doBackup = Read-Host "Create a final backup before purging? (yes/no)"
    if ($doBackup -eq "yes") {
        & (Join-Path $PSScriptRoot "backup.ps1") -DataRoot $DataRoot -BundleRoot $BundleRoot
    }
    $confirm = Read-Host "WARNING: PurgeAll permanently deletes all project data and DB volumes. Type exact DELETE to proceed"
    if ($confirm -cne "DELETE") {
        Write-Host "Aborted. Data untouched." -ForegroundColor Yellow
        exit 1
    }
    docker compose -f $composeFile --env-file $envFile down -v --rmi all
    Remove-Item -Recurse -Force $DataRoot
    Write-Host "All containers, volumes, and $DataRoot purged." -ForegroundColor Red
} else {
    docker compose -f $composeFile --env-file $envFile down --rmi local
    Write-Host "Containers removed. Data at $DataRoot preserved intact (KeepData mode)." -ForegroundColor Green
}
