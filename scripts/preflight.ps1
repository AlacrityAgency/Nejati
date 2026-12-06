<#
.SYNOPSIS
  Windows Server 2022 Preflight Readiness Check (T9.2)
#>
[CmdletBinding()]
param(
    [string]$DataRoot = "D:\BIM_Portal_Data"
)

$ErrorActionPreference = "Stop"
Write-Host "=== BIM Portal Preflight Check ===" -ForegroundColor Cyan

$os = Get-CimInstance Win32_OperatingSystem
$cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum
$ramGb = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
Write-Host "OS: $($os.Caption) | Logical CPUs: $cpu | RAM: $ramGb GB"

$driveLetter = Split-Path -Qualifier $DataRoot
$disk = Get-PSDrive -Name ($driveLetter.TrimEnd(":"))
$freeGb = [math]::Round($disk.Free / 1GB, 1)
Write-Host "Drive $driveLetter Free Space: $freeGb GB"
if ($freeGb -lt 80) {
    Write-Warning "Recommended free space on $driveLetter is >= 80 GB (50 GB data + backups)."
}

$port443 = Get-NetTCPConnection -LocalPort 443 -State Listen -ErrorAction SilentlyContinue
if ($port443) {
    Write-Warning "Port 443 is currently in use by PID $($port443.OwningProcess)."
} else {
    Write-Host "Port 443: Available" -ForegroundColor Green
}

$pbirs = Get-Service -Name "PowerBIReportServer" -ErrorAction SilentlyContinue
if ($pbirs) {
    Write-Host "PBIRS Service: $($pbirs.Status)"
} else {
    Write-Warning "PowerBIReportServer Windows service not found."
}
