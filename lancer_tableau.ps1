# Démarre l'API locale, puis le tableau de bord.
$ErrorActionPreference = "Stop"
$racine = $PSScriptRoot
$python = Join-Path $racine ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { throw "Installez d'abord le TP7 dans .venv." }
$adresse = "http://127.0.0.1:8000"
try {
    Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null
} catch {
    Write-Warning "Ollama est injoignable. Lancez ollama serve pour activer la génération."
}
function Test-Rag {
    try {
        Invoke-RestMethod "$adresse/v1/rag/stats" -TimeoutSec 2 | Out-Null
        return $true
    } catch { return $false }
}

if (-not (Test-Rag)) {
    if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
        throw "Le port 8000 est occupé par un service sans route RAG."
    }
    $api = Start-Process -FilePath $python -WorkingDirectory $racine -WindowStyle Hidden -PassThru `
        -ArgumentList "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1", "--port", "8000"
    $limite = (Get-Date).AddMinutes(3)
    while (-not (Test-Rag)) {
        $api.Refresh()
        if ($api.HasExited -or (Get-Date) -gt $limite) {
            throw "L'API RAG ne répond pas. Lancez python -m uvicorn api.main:app pour voir son journal."
        }
        Start-Sleep -Seconds 2
    }
}

if (-not (Get-NetTCPConnection -LocalPort 8503 -State Listen -ErrorAction SilentlyContinue)) {
    Start-Process -FilePath $python -WorkingDirectory $racine -WindowStyle Hidden `
        -ArgumentList "-m", "streamlit", "run", "dashboard/app.py", "--server.address", "127.0.0.1", "--server.port", "8503", "--server.headless", "true"
}
Write-Output "Tableau de bord : http://127.0.0.1:8503"
