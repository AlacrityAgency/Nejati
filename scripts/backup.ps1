<#
.SYNOPSIS
  Logical Full Backup (PostgreSQL .sql.gz via .NET GZipStream + Redis RDB + Projects snapshot + .env + manifest SHA256) (T9.3)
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

$composeDir = Join-Path $BundleRoot "compose"
if (-not (Test-Path $composeDir)) {
    $composeDir = Join-Path $BundleRoot "infra"
}
$composeFile = Join-Path $composeDir "docker-compose.prod.yml"
$envFile = Join-Path $composeDir ".env"
if (-not (Test-Path $envFile)) {
    throw "Environment file not found: $envFile"
}

$pgUser = "bim_admin"
$envLines = Get-Content -Path $envFile -ErrorAction SilentlyContinue
foreach ($line in $envLines) {
    if ($line -match '^\s*POSTGRES_USER\s*=\s*(.+?)\s*$') {
        $pgUser = $Matches[1].Trim('"', "'")
        break
    }
}

# 1. PostgreSQL pg_dumpall streamed directly through .NET System.IO.Compression.GZipStream (PS 5.1 safe, no gzip.exe needed)
$dumpFile = Join-Path $outDir "bim_portal_all.sql.gz"
Write-Host "[1/4] Dumping PostgreSQL (pg_dumpall) -> $dumpFile..." -ForegroundColor Cyan
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = "docker"
$psi.Arguments = "compose -f `"$composeFile`" --env-file `"$envFile`" exec -T postgres pg_dumpall -U $pgUser"
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.UseShellExecute = $false
$psi.CreateNoWindow = $true

$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
[void]$proc.Start()
$errTask = $proc.StandardError.ReadToEndAsync()

$fs = [System.IO.File]::Create($dumpFile)
$gz = New-Object System.IO.Compression.GZipStream($fs, [System.IO.Compression.CompressionLevel]::Optimal)
try {
    $proc.StandardOutput.BaseStream.CopyTo($gz)
} finally {
    $gz.Dispose()
    $fs.Dispose()
}
$proc.WaitForExit()
$pgErr = $errTask.GetAwaiter().GetResult()
if ($proc.ExitCode -ne 0) {
    throw "pg_dumpall failed (exit $($proc.ExitCode)): $pgErr"
}

# 2. Redis BGSAVE & RDB snapshot
Write-Host "[2/4] Snapshotting Redis (BGSAVE -> redis_dump.rdb)..." -ForegroundColor Cyan
$lastSaveBefore = (& docker compose -f $composeFile --env-file $envFile exec -T redis redis-cli LASTSAVE | Out-String).Trim()
if ($LASTEXITCODE -ne 0) { throw "Failed to query Redis LASTSAVE" }

& docker compose -f $composeFile --env-file $envFile exec -T redis redis-cli BGSAVE | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Redis BGSAVE failed" }

$saved = $false
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    $lastSaveAfter = (& docker compose -f $composeFile --env-file $envFile exec -T redis redis-cli LASTSAVE | Out-String).Trim()
    if ($LASTEXITCODE -eq 0 -and $lastSaveAfter -ne $lastSaveBefore) {
        $saved = $true
        break
    }
}
if (-not $saved) {
    Write-Warning "Redis BGSAVE did not advance LASTSAVE within 60s; issuing synchronous SAVE..."
    & docker compose -f $composeFile --env-file $envFile exec -T redis redis-cli SAVE | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Redis SAVE fallback failed" }
}

$redisDumpFile = Join-Path $outDir "redis_dump.rdb"
& docker compose -f $composeFile --env-file $envFile cp redis:/data/dump.rdb $redisDumpFile
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $redisDumpFile)) {
    throw "Failed to copy Redis /data/dump.rdb to $redisDumpFile"
}

# 3. Projects directory snapshot (robocopy handles >50 GB reliably without PS 5.1 Compress-Archive 2 GB limit)
$projectsSrc = Join-Path $DataRoot "Projects"
$projectsDst = Join-Path $outDir "Projects"
$projectsFileCount = 0
Write-Host "[3/4] Backing up Projects directory ($projectsSrc -> $projectsDst)..." -ForegroundColor Cyan
if (Test-Path $projectsSrc) {
    New-Item -ItemType Directory -Force -Path $projectsDst | Out-Null
    & robocopy $projectsSrc $projectsDst /E /Z /R:2 /W:2 /NP /NFL /NDL | Out-Null
    $rc = $LASTEXITCODE
    $global:LASTEXITCODE = 0
    if ($rc -ge 8) {
        throw "robocopy backup of $projectsSrc failed with exit code $rc"
    }
    $projectsFileCount = (Get-ChildItem -Path $projectsDst -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count
} else {
    Write-Warning "Projects directory not found at $projectsSrc; skipping Projects snapshot."
}

# 4. Copy .env & write SHA-256 manifest
Write-Host "[4/4] Writing .env.backup and SHA-256 manifest.json..." -ForegroundColor Cyan
Copy-Item $envFile (Join-Path $outDir ".env.backup")

$pgHash = (Get-FileHash -Path $dumpFile -Algorithm SHA256).Hash
$redisHash = (Get-FileHash -Path $redisDumpFile -Algorithm SHA256).Hash
@{
    timestamp             = $ts
    dump_file             = "bim_portal_all.sql.gz"
    sha256                = $pgHash
    redis_rdb_file        = "redis_dump.rdb"
    redis_rdb_sha256      = $redisHash
    projects_snapshot_dir = "Projects"
    projects_file_count   = $projectsFileCount
} | ConvertTo-Json | Set-Content -Path (Join-Path $outDir "manifest.json") -Encoding UTF8

Write-Host "Backup completed: $outDir" -ForegroundColor Green
