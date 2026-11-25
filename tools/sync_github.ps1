$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$logDirectory = Join-Path $PSScriptRoot "logs"
$logFile = Join-Path $logDirectory "github-sync.log"
$env:GIT_TERMINAL_PROMPT = "0"
$env:GCM_INTERACTIVE = "Never"

New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null

function Write-Log([string] $message) {
    Add-Content -LiteralPath $logFile -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $message"
}

try {
    Set-Location $projectRoot
    Write-Log "Start synchronisatiecontrole."
    git -c credential.interactive=false fetch origin main --quiet
    if ($LASTEXITCODE -ne 0) {
        throw "GitHub kon niet worden bereikt of de opgeslagen aanmelding is niet beschikbaar."
    }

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
    git -c credential.interactive=false push origin HEAD:main --quiet
    if ($LASTEXITCODE -ne 0) {
        throw "De wijzigingen konden niet naar GitHub worden gepubliceerd."
    }
    Write-Log "Wijzigingen gepubliceerd op GitHub."
}
catch {
    Write-Log "Synchronisatie mislukt: $($_.Exception.Message)"
    exit 1
}
