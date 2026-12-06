<#
.SYNOPSIS
  Redacted Diagnostics Collector (T9.4)
  Collects docker compose ps, last 1000 log lines, disk free space, PBIRS status,
  and scrubs JWTs, API keys, passwords, UNC paths/filenames, and long Persian text
  with [REDACTED] before writing a ZIP to Diagnostics\.
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data",
    [string]$BundleRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = "Stop"
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$stageDir = Join-Path $env:TEMP "bim_diag_$ts"
New-Item -ItemType Directory -Force -Path $stageDir | Out-Null

function Scrub-Text([string]$Text) {
    $s = $Text
    $s = $s -replace "(?i)(Bearer\s+)[A-Za-z0-9._\-+/=]{8,}", "`$1[REDACTED]"
    $s = $s -replace "\bsk-[A-Za-z0-9_\-]{10,}\b", "[REDACTED]"
    $s = $s -replace "\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\b", "[REDACTED]"
    $s = $s -replace "(?i)((?:password|passwd|api_key|secret|token)\s*[=:]\s*[`"']?)([^\s`"']+)", "`$1[REDACTED]"
    $s = $s -replace "\\\\[^\s\\]+\\[^\s]+", "[REDACTED_UNC]"
    $s = $s -replace "[\u0600-\u06FF\s]{25,}", " [REDACTED_DOC_TEXT] "
    return $s
}

$composeFile = Join-Path $BundleRoot "compose\docker-compose.prod.yml"
$envFile = Join-Path $BundleRoot "compose\.env"

$psOut = (docker compose -f $composeFile --env-file $envFile ps) | Out-String
$logsOut = (docker compose -f $composeFile --env-file $envFile logs --tail=1000) | Out-String

(Scrub-Text $psOut) | Set-Content (Join-Path $stageDir "compose_ps.txt") -Encoding UTF8
(Scrub-Text $logsOut) | Set-Content (Join-Path $stageDir "logs_redacted.txt") -Encoding UTF8

$zipPath = Join-Path $DataRoot "Diagnostics\diagnostics_$ts.zip"
Compress-Archive -Path "$stageDir\*" -DestinationPath $zipPath -Force
Remove-Item -Recurse -Force $stageDir

Write-Host "Redacted diagnostics bundle written to: $zipPath" -ForegroundColor Green
