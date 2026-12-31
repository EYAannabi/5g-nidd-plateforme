# Détection d'intrusions 5G : une plateforme Big Data

Projet du module Big Data (3TEL, ENIT).
Dataset : **5G-NIDD** (1,2 million de flux réseau).

## 1. Objectif

Construire une chaîne complète :

1. apprendre à reconnaître le trafic malveillant ;
2. étudier le passage à l'échelle avec Spark ;
3. déployer le modèle dans une interface ;
4. stocker chaque décision dans Elasticsearch ;
5. superviser l'ensemble avec Kibana.

## 2. Données

- 1 215 869 flux après suppression des doublons.
- 44 attributs par flux (protocole, tailles, débits, délais).
- 9 classes : trafic normal et 8 attaques
  (UDPFlood, HTTPFlood, SlowrateDoS, TCPConnectScan,
  SYNScan, UDPScan, SYNFlood, ICMPFlood).

Le fichier `Combined.csv` (275 Mo) dépasse la limite de GitHub.
Il n'est donc pas dans le dépôt : le dataset 5G-NIDD
(Université d'Oulu) est à télécharger et à placer à côté de ce
README. Il n'est utile que pour rejouer les notebooks.

## 3. Méthodologie

| Étape | Contenu |
|---|---|
| Semaine 1-2 | scikit-learn : `projet_bigdata.ipynb` |
| Semaine 3 | Spark MLlib : `projet_spark.ipynb` |
| Extension | Données synthétiques (CTGAN) |
| Déploiement | Interface Streamlit |
| Semaines 5-7 | Elasticsearch et Kibana |

### Sélection des variables : le cas de `Offset`

`Offset` est la position d'un enregistrement dans le fichier de
capture, comparable à un numéro de page.
Dans 5G-NIDD, chaque attaque a été capturée dans un fichier
distinct : cette variable décrit donc la collecte, pas le trafic.

- Avec `Offset`, les premiers notebooks atteignent F1 = 0,987.
- Ces scores sont valables sur ce dataset, mais `Offset` ne
  se retrouve pas sur un autre réseau.
- Le modèle déployé ne l'utilise pas : sa décision repose
  uniquement sur les caractéristiques du trafic.

### Modèle déployé

- HistGradientBoosting (scikit-learn), 9 classes.
- Entraîné sur 1,1 million de flux.
- Évalué sur 60 000 flux jamais vus (jeu de test des notebooks).
- Choix du modèle sur une validation prélevée dans
  l'entraînement ; le jeu de test n'est utilisé qu'une fois.
- Script : `projet/entrainer_modele_final.py`.

**Les prédictions de l'interface viennent de ce modèle
scikit-learn.** Spark sert à l'étude du passage à l'échelle
(section 5) ; aucun modèle Spark n'est servi.

## 4. Résultats

| Mesure | Valeur |
|---|---|
| F1 (binaire) | 0,84 |
| Attaques détectées | 99,96 % |
| AUC | 0,872 |

(36 410 attaques détectées sur 36 426.)

### Trois niveaux de décision

Le modèle précise le type d'attaque. Les flux sont classés :

| Niveau | Signification |
|---|---|
| Alerte | Attaque identifiée |
| Suspect | Trafic UDP à confirmer |
| Normal | Aucune alerte |

- **Alerte** : 13 857 flux, justifiés dans **99,99 %** des cas.
  Le type d'attaque est correct dans 99,6 % des cas.
- **Suspect** : 36 333 flux. Les attaques UDPFlood et une partie
  du trafic normal ont des caractéristiques proches ; ces flux
  sont signalés « à confirmer » plutôt que comptés comme sûrs.

### Détection par type d'attaque

| Type | Détectés |
|---|---|
| HTTPFlood | 99,99 % |
| UDPFlood | 99,93 % |
| Les 6 autres | 100 % |

## 5. Passage à l'échelle : scikit-learn et Spark

Mesures faites sur un autre PC (WSL2, 24 Go de RAM, 10 cœurs).
Random Forest de 50 arbres ; jeu d'entraînement dupliqué de 1 à
40 fois (bruit de 1 %) ; même jeu de test ; Spark en `local[*]`.

| Lignes | scikit-learn | Spark |
|---|---|---|
| 1,0 M | **19 s** | 31 s |
| 4,9 M | 158 s | **121 s** |
| 9,7 M | 339 s | **225 s** |
| 19,5 M | 754 s | **404 s** |
| 38,9 M | arrêté (mémoire) | **870 s** |

- Petites données : scikit-learn est plus rapide.
- À partir de 5 millions de lignes : Spark est plus rapide.
- À 39 millions : seul Spark termine ; scikit-learn est arrêté
  par manque de mémoire (plus de 23,6 Go).
- Le F1 est comparable (0,98 à 0,99) : Spark ne change pas
  la qualité du modèle, il permet de traiter plus de données.

Limites de cette mesure : un seul PC, une seule exécution
pour 20 M et 39 M de lignes. Ces mesures figurent dans Kibana
(index `nidd-benchmark`) et dans la page « Modèle et résultats ».

## 6. Architecture

```
Données / interface
        |
        v
Elasticsearch  (stockage)
        |
        v
Kibana  (tableau de bord)
```

1. L'interface Streamlit applique le modèle à un flux ou un fichier.
2. Chaque prédiction est envoyée à Elasticsearch (index
   `nidd-interface`).
3. Le script `indexer.py` charge aussi les 60 000 flux de test,
   le benchmark et les données synthétiques.
4. Kibana lit ces index et affiche le tableau de bord, actualisé
   toutes les 10 secondes.

Elasticsearch et Kibana sont facultatifs pour la détection : sans
eux, l'interface fonctionne, seule la supervision est absente.

## 7. Mise en œuvre pas à pas

Windows 11, sans Docker, sans droits administrateur.
Prévoir 8 Go de RAM libres et 3 Go de disque.

### 7.1 Récupérer le projet

```powershell
git clone https://github.com/EYAannabi/5g-nidd-plateforme.git
cd 5g-nidd-plateforme\projet
```

### 7.2 Installer Python et les dépendances

Python 3.14 est requis.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 7.3 Lancer l'interface seule (2 minutes)

Le modèle est déjà dans le dépôt : aucun entraînement
n'est nécessaire.

```powershell
cd interface
..\venv\Scripts\streamlit.exe run app.py
```

Ouvrir http://localhost:8501. La détection fonctionne ;
la page « Surveillance » demande l'étape suivante.

### 7.4 Ajouter Elasticsearch et Kibana

**Vocabulaire.**

| Terme | Équivalent |
|---|---|
| Index | Une table |
| Document | Une ligne |
| Data view | Un index vu par Kibana |
| Panel (Lens) | Un graphique |
| Dashboard | Une page de graphiques |
| Discover | Explorateur de lignes |

**Fonctionnement sous Windows (sans Docker).**

- Elasticsearch et Kibana sont distribués en archives
  `.zip` pour Windows. On les extrait dans un dossier
  (`C:\elastic`) : il n'y a rien à « installer » au sens
  habituel, ni droits administrateur, ni machine virtuelle.
- Chaque archive contient son propre environnement
  d'exécution : un JDK Java pour Elasticsearch, Node.js
  pour Kibana.
- Une fois lancés, ce sont de simples programmes Windows
  (`java.exe` et `node.exe`), visibles dans le Gestionnaire
  des tâches. Ils s'arrêtent à la fermeture de la session
  ou avec `arreter_elastic.ps1`.
- Ils communiquent par le réseau local (HTTP) :

| Programme | Adresse | Rôle |
|---|---|---|
| Elasticsearch | `127.0.0.1:9200` | Base de données |
| Kibana | `127.0.0.1:5601` | Page web |
| Interface | `localhost:8501` | Application |

- Kibana lit les données en interrogeant Elasticsearch.
  L'interface et les scripts Python y écrivent par HTTP.
- Les données sont conservées dans le sous-dossier `data`
  d'Elasticsearch : elles survivent à un redémarrage.
- Adresses limitées à `127.0.0.1` : rien n'est accessible
  depuis un autre ordinateur (la sécurité d'Elasticsearch est
  désactivée, acceptable pour une démonstration locale).
- Docker ferait la même chose dans un conteneur ; ici les
  programmes tournent directement sur Windows.

**Installation** (une seule fois, 10 à 20 minutes).
Depuis le dossier `projet` :

```powershell
.\elastic\installer_elastic.ps1
```

Le script télécharge Elasticsearch et Kibana 9.5.9, vérifie
l'empreinte SHA-512, extrait dans `C:\elastic` et applique
`elastic/config/` (nœud unique, sécurité désactivée,
1 Go de mémoire).

**Démarrage** (environ 9 minutes) :

```powershell
.\elastic\demarrer_elastic.ps1
```

**Chargement des données** :

```powershell
.\venv\Scripts\python.exe elastic\indexer.py
.\venv\Scripts\python.exe elastic\kibana_setup.py
```

Le premier script remplit les index ; le second crée le
tableau de bord.

**Utilisation.**

- Kibana : http://localhost:5601, tableau de bord
  « Détection d'intrusions 5G-NIDD ».
- Interface : relancer la commande de l'étape 7.3 ; chaque
  prédiction apparaît dans Kibana en moins de 10 secondes.

**Arrêt** : `.\elastic\arreter_elastic.ps1`.

### 7.5 Tout lancer en une commande

Une fois l'installation faite (7.2 et 7.4) :

```powershell
.\lancer_plateforme.ps1
```

### 7.5 bis Rôle des scripts PowerShell

**`elastic/installer_elastic.ps1`** (une seule fois)
- Télécharge Elasticsearch et Kibana 9.5.9.
- Vérifie l'empreinte SHA-512 de chaque archive.
- Extrait dans `C:\elastic` et applique la configuration
  du dossier `elastic/config/`.

**`elastic/demarrer_elastic.ps1`**
- Lance Elasticsearch, attend qu'il réponde.
- Lance Kibana (environ 9 minutes), attend qu'il réponde.
- Note les numéros de processus dans `C:\elastic\pids.txt`.

**`elastic/arreter_elastic.ps1`**
- Arrête uniquement les processus notés dans `pids.txt`.
- Ne touche à aucun autre programme.

**`lancer_plateforme.ps1`**
- Enchaîne : démarrage, indexation, création du tableau
  de bord, ouverture du navigateur, lancement de l'interface.
- À utiliser le jour de la démonstration.

Scripts Python associés :

- `elastic/indexer.py` : remplit Elasticsearch.
- `elastic/kibana_setup.py` : crée le tableau de bord.

### 7.6 Vérifier l'installation

```powershell
cd interface
..\venv\Scripts\python.exe test_app.py
```

Le test affiche les cinq pages, compare 27 prédictions de
l'interface au modèle appelé directement, et analyse un
fichier de 45 flux.

### 7.7 Rejouer l'entraînement (facultatif)

Nécessite `Combined.csv` à côté du README.

- Notebooks : `projet_bigdata.ipynb` (scikit-learn),
  `projet_spark.ipynb` (Spark).
- Modèle déployé (environ 2 minutes) :
  ```powershell
  .\venv\Scripts\python.exe entrainer_modele_final.py
  ```
- Données synthétiques : `generation_gan.ipynb`, dans un
  environnement séparé (CTGAN), kernel « Python (venv_gan) ».

### 7.8 Conteneur (facultatif)

```powershell
docker build -t nidd-interface interface
docker run -p 8501:8501 nidd-interface
```

Le Dockerfile n'a pas pu être testé : Docker n'est pas
installé sur le PC de développement.

## 8. Limites et perspectives

- Les attaques UDPFlood sont proches du trafic normal : environ
  58 % du trafic normal de test est signalé (au niveau
  « Suspect » pour l'essentiel).
- Sur le jeu de test, 21 751 flux partagent exactement les
  mêmes caractéristiques qu'un flux d'une autre classe : un
  modèle qui analyse chaque flux isolément atteint là sa limite.
- Le découpage entraînement/test est aléatoire ; un découpage
  par session de capture donnerait une mesure plus stricte.
- Perspectives : variables de contexte (fenêtres de flux
  successifs), évaluation par session de capture, entraînement
  Spark distribué sur plusieurs machines.
- Les données synthétiques (GAN) sont reconnaissables
  (AUC 1,0) : elles servent à tester la plateforme.

## 9. Contenu du dépôt

```
projet/
  projet_bigdata.ipynb   semaines 1-2
  projet_spark.ipynb     semaine 3
  generation_gan.ipynb   données synthétiques
  entrainer_modele_final.py
  lancer_plateforme.ps1
  interface/             application, modèle, tests
  elastic/               installation, indexation, Kibana
DEMO.md                  déroulé de la démonstration
docs/capture2/           captures d'écran
```

Test de l'interface :
```powershell
cd projet\interface
..\venv\Scripts\python.exe test_app.py
```

Démonstration : voir [DEMO.md](DEMO.md).
