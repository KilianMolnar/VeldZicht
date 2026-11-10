$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$logDirectory = Join-Path $PSScriptRoot "logs"
$logFile = Join-Path $logDirectory "github-sync.log"

New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null

function Write-Log([string] $message) {
    Add-Content -LiteralPath $logFile -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $message"
}

try {
    Set-Location $projectRoot
    git fetch origin main --quiet

    $localCommit = (git rev-parse HEAD).Trim()
    $remoteCommit = (git rev-parse origin/main).Trim()

    if ($localCommit -ne $remoteCommit) {
        git merge-base --is-ancestor HEAD origin/main
        if ($LASTEXITCODE -eq 0) {
            Write-Log "GitHub bevat nieuwere wijzigingen. Geen lokale wijzigingen gepubliceerd."
            exit 0
        }

        git merge-base --is-ancestor origin/main HEAD
        if ($LASTEXITCODE -ne 0) {
            Write-Log "Lokale en GitHub-geschiedenis lopen uiteen. Geen lokale wijzigingen gepubliceerd."
            exit 0
        }
    }

    git add --all
    $pending = git diff --cached --quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Log "Geen projectwijzigingen gevonden."
        exit 0
    }

    git commit -m "Werk Veldzicht automatisch bij" --quiet
    git push origin HEAD:main --quiet
    Write-Log "Wijzigingen gepubliceerd op GitHub."
}
catch {
    Write-Log "Synchronisatie mislukt: $($_.Exception.Message)"
    exit 1
}
