# Détection d'intrusions 5G : plateforme Big Data (5G-NIDD)

Projet du module **Big Data (3TEL, ENIT)**. Une chaîne complète, des données brutes à la supervision :

```
5G-NIDD (1,2 M de flux)  →  scikit-learn / Spark MLlib  →  modèle  →  interface Streamlit
                                   ↑                                       │ chaque prédiction
                          données synthétiques (GAN)                       ▼
                                                               Elasticsearch  →  tableau de bord Kibana
```

| Semaine | Travail | Où |
|---|---|---|
| 1-2 | Exploration et modèles scikit-learn | `projet/projet_bigdata.ipynb` |
| 3 | Même pipeline sur Spark (PySpark MLlib) | `projet/projet_spark.ipynb` |
| (extra) | Données synthétiques avec un GAN (CTGAN) | `projet/generation_gan.ipynb` |
| (extra) | Interface de prédiction (déploiement) | `projet/interface/` |
| 5-7 | Stockage dans Elasticsearch, tableau de bord Kibana | `projet/elastic/` |

La distribution sur plusieurs machines (semaine 4) n'a pas été retenue : tout tourne sur un seul PC (Spark en mode `local[*]`).

## Résultats

Modèle officiel : **HistGradientBoosting à 9 classes, sans la variable `Offset`**, évalué sur 60 000 flux de test jamais vus.

| F1 | Attaques détectées (rappel) | Précision des alertes | AUC |
|---|---|---|---|
| 0,831 | 93,8 % | 74,6 % | 0,873 |

Comparaison de moteurs (300 000 flux, temps d'entraînement) : scikit-learn 9,6 s contre Spark 17,1 s pour la forêt aléatoire. À cette taille, scikit-learn est plus rapide ; Spark devient utile quand les données ne tiennent plus en mémoire.

### Le piège `Offset`

`Offset` est **la position de l'enregistrement dans le fichier de capture**, comme un numéro de page. Dans 5G-NIDD chaque type d'attaque a été capturé dans un fichier distinct : le numéro de page révèle donc la réponse (fuite de données). Un modèle qui l'utilise atteint F1 0,987, mais il est inutilisable en conditions réelles : en changeant seulement ce numéro, une vraie attaque UDPFlood passe de 100 % à 0 % de probabilité d'attaque.

Nous avons donc retiré `Offset` (et `Seq`, pour la même raison). Les scores baissent (0,987 → 0,724 avec une forêt aléatoire), puis remontent à **0,831** en entraînant un modèle à 9 classes (le type d'attaque aide le modèle), choisi sur un jeu de validation prélevé dans l'entraînement et évalué une seule fois sur le jeu de test.

**Les scores des notebooks des semaines 1 à 3 (0,97 à 0,99) ont été calculés avec `Offset`** : seuls les temps y sont comparables entre moteurs.

### Limites connues

- Environ la moitié du trafic normal du jeu de test (11 647 flux sur 23 574) déclenche une fausse alerte : le modèle privilégie la détection des attaques (94 %) au prix de nombreuses fausses alarmes. Le modèle sans Offset précédent (forêt aléatoire binaire) faisait l'inverse : 8 % de fausses alarmes mais 40 % d'attaques manquées.
- Les attaques UDPFlood ressemblent beaucoup au trafic normal une fois `Offset` retiré : elles sont les plus souvent manquées.
- Les données synthétiques du GAN sont reconnaissables (un classifieur les distingue des vraies avec une AUC de 1,0) : elles servent à tester la plateforme, pas à remplacer les vraies données.

## Contenu du dépôt

```
projet/
  projet_bigdata.ipynb       semaines 1-2 (scikit-learn)
  projet_spark.ipynb         semaine 3 (Spark)
  generation_gan.ipynb       données synthétiques (CTGAN)
  predictions_rf.csv         jeu de test (60 000 flux) et prédictions
  requirements.txt           dépendances Python (notebooks, interface, Elasticsearch)
  lancer_plateforme.ps1      démarre tout, dans l'ordre
  interface/                 application Streamlit (app.py, modèle, exemples, Dockerfile, tests)
  elastic/                   installation, démarrage, indexation, tableau de bord Kibana
  donnees_synthetiques/      flux générés par le GAN
DEMO.md                      déroulé de la démonstration, pas à pas
```

Le fichier `Combined.csv` (275 Mo, dépassant la limite de GitHub) n'est pas dans le dépôt. Le dataset **5G-NIDD** (Université d'Oulu) est publié en accès libre : à télécharger puis à placer à côté de ce README sous le nom `Combined.csv`. Il n'est nécessaire que pour rejouer les notebooks ; l'interface, Elasticsearch et Kibana fonctionnent sans lui.

## Installation (Windows 11, sans Docker)

Prérequis : Python 3.14, 8 Go de RAM libres au minimum pour Elasticsearch + Kibana, environ 3 Go de disque.

```powershell
cd projet
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\elastic\installer_elastic.ps1        # une fois : télécharge Elasticsearch et Kibana 9.5.9 dans C:\elastic
```

## Lancement

```powershell
cd projet
.\lancer_plateforme.ps1
```

Le script démarre Elasticsearch et Kibana (environ 9 minutes), charge les données et le tableau de bord, ouvre le navigateur, puis lance l'interface : http://localhost:8501 (interface) et http://localhost:5601 (Kibana). Pour tout arrêter : `.\elastic\arreter_elastic.ps1`.

L'interface seule (sans Elasticsearch ni Kibana) se lance avec :

```powershell
cd projet\interface
..\venv\Scripts\streamlit.exe run app.py
```

Pour la conteneuriser : `docker build -t nidd-interface projet/interface` (Dockerfile fourni, non testé car Docker n'est pas installé sur le PC de développement).

## Tests

```powershell
cd projet\interface
..\venv\Scripts\python.exe test_app.py
```

Vérifie que les cinq pages s'affichent et que l'interface donne exactement les mêmes probabilités que le modèle appelé directement.

## Démonstration

Voir [DEMO.md](DEMO.md).
