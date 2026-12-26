
param(
    [string]$BackupRoot = (Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'SkillGraphBackups')
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $projectRoot '.env.local'
$composeFile = Join-Path $projectRoot 'compose.yaml'
$composeArgs = @('compose', '--file', $composeFile, '--env-file', $envFile)

function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker exited with code $LASTEXITCODE." }
}

$running = Invoke-Docker @composeArgs ps --status running --quiet neo4j
if (-not $running) { throw 'Start the local SkillGraph Neo4j service before creating a backup.' }

$backupDir = Join-Path ([System.IO.Path]::GetFullPath($BackupRoot)) (
    (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
)
New-Item -ItemType Directory -Path $backupDir | Out-Null

try {
    Invoke-Docker @composeArgs stop neo4j
    $dumpArgs = @(
        'run', '--rm', '-T', '--no-deps', '--volume', "$($backupDir):/backups",
        '--entrypoint', 'neo4j-admin', 'neo4j', 'database', 'dump', 'neo4j', '--to-path=/backups'
    )
    Invoke-Docker @composeArgs @dumpArgs
    $dump = Get-Item -LiteralPath (Join-Path $backupDir 'neo4j.dump')
    if ($dump.Length -eq 0) { throw 'Neo4j returned an empty dump.' }
    $hash = Get-FileHash -LiteralPath $dump.FullName -Algorithm SHA256
    Set-Content -LiteralPath (Join-Path $backupDir 'neo4j.dump.sha256') -Encoding ascii -Value (
        $hash.Hash.ToLowerInvariant() + '  neo4j.dump'
    )
}
finally {
    Invoke-Docker @composeArgs up -d --wait neo4j
}

Write-Output $dump.FullName
