# Lance toute la plateforme : Elasticsearch + Kibana (environ 9 minutes), puis l'interface Streamlit.
# Utilisation (depuis le dossier projet) :  .\lancer_plateforme.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
& .\elastic\demarrer_elastic.ps1
Write-Host "Chargement des données dans Elasticsearch (indexation + tableau de bord) ..."
.\venv\Scripts\python.exe elastic\indexer.py
.\venv\Scripts\python.exe elastic\kibana_setup.py
Start-Process "http://localhost:5601/app/dashboards#/view/nidd-dashboard"
Start-Process "http://localhost:8501"
Set-Location interface
..\venv\Scripts\streamlit.exe run app.py
