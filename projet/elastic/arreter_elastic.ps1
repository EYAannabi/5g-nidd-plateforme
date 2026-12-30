# Arrête Elasticsearch et Kibana lancés par demarrer_elastic.ps1 (seulement ces processus).
$pidFile = "C:\elastic\pids.txt"
if (-not (Test-Path $pidFile)) { Write-Host "Rien à arrêter (aucun fichier $pidFile)."; exit }
foreach ($ligne in Get-Content $pidFile) {
    $nom, $id = $ligne -split "="
    if (Get-Process -Id $id -ErrorAction SilentlyContinue) {
        taskkill /PID $id /T /F | Out-Null
        Write-Host "$nom arrêté (PID $id)."
    }
}
Remove-Item $pidFile
