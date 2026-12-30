# Démarre Elasticsearch puis Kibana (installés dans C:\elastic).
# Utilisation :  .\elastic\demarrer_elastic.ps1
$ErrorActionPreference = "Stop"
$racine = "C:\elastic"
$es = Join-Path $racine "elasticsearch-9.5.9"
$kb = Join-Path $racine "kibana-9.5.9"
$pidFile = Join-Path $racine "pids.txt"
New-Item -ItemType Directory -Force (Join-Path $racine "logs") | Out-Null

function Test-Url($url) {
    try { return (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 }
    catch { return $false }
}

if (-not (Test-Path $es) -or -not (Test-Path $kb)) { throw "Elasticsearch ou Kibana introuvable dans $racine" }
if (Test-Path $pidFile) { Remove-Item $pidFile }

# --- Elasticsearch
if (Test-Url "http://127.0.0.1:9200") {
    Write-Host "Elasticsearch tourne déjà."
} else {
    Write-Host "Démarrage d'Elasticsearch..."
    $p = Start-Process -FilePath (Join-Path $es "bin\elasticsearch.bat") -WindowStyle Minimized -PassThru `
         -RedirectStandardOutput (Join-Path $racine "logs\es.out.log") -RedirectStandardError (Join-Path $racine "logs\es.err.log")
    "es=$($p.Id)" | Add-Content $pidFile
    for ($i = 0; $i -lt 90 -and -not (Test-Url "http://127.0.0.1:9200/_cluster/health?wait_for_status=yellow&timeout=2s"); $i++) { Start-Sleep 2 }
    if (-not (Test-Url "http://127.0.0.1:9200")) { throw "Elasticsearch n'a pas démarré (voir C:\elastic\logs)" }
}
Write-Host "Elasticsearch prêt : http://127.0.0.1:9200"

# --- Kibana (le premier démarrage peut prendre plusieurs minutes)
if (Test-Url "http://127.0.0.1:5601/api/status") {
    Write-Host "Kibana tourne déjà."
} else {
    Write-Host "Démarrage de Kibana (jusqu à 20 minutes la première fois)..."
    $p = Start-Process -FilePath (Join-Path $kb "bin\kibana.bat") -WindowStyle Minimized -PassThru `
         -RedirectStandardOutput (Join-Path $racine "logs\kibana.out.log") -RedirectStandardError (Join-Path $racine "logs\kibana.err.log")
    "kibana=$($p.Id)" | Add-Content $pidFile
    for ($i = 0; $i -lt 800 -and -not (Test-Url "http://127.0.0.1:5601/api/status"); $i++) { Start-Sleep 3 }
    if (-not (Test-Url "http://127.0.0.1:5601/api/status")) { throw "Kibana n'a pas démarré (voir C:\elastic\logs)" }
}
Write-Host "Kibana prêt : http://localhost:5601"
