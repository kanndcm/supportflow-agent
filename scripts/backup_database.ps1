$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$LogDirectory = Join-Path $ProjectRoot "logs"
$BackupDirectory = Join-Path $ProjectRoot "backups"
$LogFile = Join-Path $LogDirectory "database_backup.log"

New-Item -ItemType Directory -Force $LogDirectory, $BackupDirectory | Out-Null

function Write-BackupLog {
    param([string]$Message)

    $Line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Message"
    Add-Content -LiteralPath $LogFile -Value $Line -Encoding utf8
    Write-Host $Line
}

try {
    Write-BackupLog "Starting database backup."

    if (-not (Test-Path ".env.docker")) {
        throw ".env.docker does not exist."
    }

    $Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
    $FileName = "supportflow_$Timestamp.dump"
    $ContainerDump = "/tmp/$FileName"
    $LocalDump = Join-Path $BackupDirectory $FileName

    $BackupCommand = 'set -eu; pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f "$1"; pg_restore --list "$1" >/dev/null; echo BACKUP_ARCHIVE_VALID'

    & docker compose --env-file .env.docker exec -T db sh -c $BackupCommand sh $ContainerDump

    if ($LASTEXITCODE -ne 0) {
        throw "PostgreSQL backup or archive validation failed."
    }

    & docker cp "supportflow-db:$ContainerDump" $LocalDump

    if ($LASTEXITCODE -ne 0) {
        throw "Failed to copy backup to Windows."
    }

    if (-not (Test-Path -LiteralPath $LocalDump)) {
        throw "Local backup file does not exist."
    }

    $Backup = Get-Item -LiteralPath $LocalDump

    if ($Backup.Length -le 0) {
        throw "Local backup file is empty."
    }

    Write-BackupLog "Backup succeeded: $FileName, $($Backup.Length) bytes."

    # Historical backups are intentionally never deleted.
    $ExistingBackups = @(
        Get-ChildItem -LiteralPath $BackupDirectory -Filter "supportflow_*.dump" -File
    )

    & docker compose --env-file .env.docker exec -T db rm -f $ContainerDump

    if ($LASTEXITCODE -ne 0) {
        Write-BackupLog "Warning: temporary container backup could not be removed."
    }

    Write-BackupLog "Backup completed. Total local backups: $($ExistingBackups.Count). No historical backups were deleted."
    exit 0
}
catch {
    Write-BackupLog "Backup failed: $($_.Exception.Message)"
    exit 1
}
