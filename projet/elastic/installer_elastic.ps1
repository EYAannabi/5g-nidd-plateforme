# Installe Elasticsearch + Kibana 9.5.9 dans C:\elastic (Windows, sans Docker, sans droits administrateur).
# Télécharge ~800 Mo, vérifie les empreintes SHA-512, extrait, applique la configuration du projet.
# Utilisation :  .\elastic\installer_elastic.ps1        (compter 10 à 20 minutes)
$ErrorActionPreference = "Stop"
$version = "9.5.9"
$racine = "C:\elastic"
$ici = Split-Path -Parent $MyInvocation.MyCommand.Path
New-Item -ItemType Directory -Force $racine | Out-Null

function Installer($nom, $dossier) {
    if (Test-Path (Join-Path $racine $dossier)) { Write-Host "$nom déjà installé."; return }
    $fichier = "$nom-$version-windows-x86_64.zip"
    $url = "https://artifacts.elastic.co/downloads/$nom/$fichier"
    $zip = Join-Path $racine $fichier
    Write-Host "Téléchargement de $fichier ..."
    Invoke-WebRequest $url -OutFile $zip -UseBasicParsing
    $attendu = ((Invoke-WebRequest "$url.sha512" -UseBasicParsing).Content -split "\s+")[0].Trim().ToLower()
    $reel = (Get-FileHash $zip -Algorithm SHA512).Hash.ToLower()
    if ($attendu -ne $reel) { Remove-Item $zip; throw "Empreinte SHA-512 incorrecte pour $fichier" }
    Write-Host "Empreinte vérifiée, extraction ..."
    tar -xf $zip -C $racine
    Remove-Item $zip
}

Installer "elasticsearch" "elasticsearch-$version"
Installer "kibana" "kibana-$version"

$es = Join-Path $racine "elasticsearch-$version"
$kb = Join-Path $racine "kibana-$version"
$ymlEs = Join-Path $es "config\elasticsearch.yml"
$ymlKb = Join-Path $kb "config\kibana.yml"
if (-not (Select-String -Path $ymlEs -Pattern "nidd-demo" -Quiet)) {
    Get-Content (Join-Path $ici "config\elasticsearch.append.yml") | Add-Content $ymlEs
}
if (-not (Select-String -Path $ymlKb -Pattern "Big Data 3TEL" -Quiet)) {
    Get-Content (Join-Path $ici "config\kibana.append.yml") | Add-Content $ymlKb
}
Copy-Item (Join-Path $ici "config\heap.options") (Join-Path $es "config\jvm.options.d\heap.options") -Force
Write-Host "Installation terminée. Étape suivante : .\elastic\demarrer_elastic.ps1"
