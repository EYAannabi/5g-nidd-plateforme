# Démonstration (≈ 12 minutes)

**Message de la démo.**
Un flux réseau arrive, la plateforme dit s'il est malveillant,
garde la trace de la décision, et un tableau de bord
permet de superviser l'ensemble.

**Plan.**

1. Accueil
2. Analyser un flux
3. Analyser un fichier
4. Surveillance
5. Tableau de bord Kibana
6. Modèle et passage à l'échelle

## Préparation (15 minutes avant)

1. Fermer Jupyter et Spark (mémoire).
2. Lancer :
   ```powershell
   cd "C:\Users\MSI\Desktop\3ATEL\BIG data\projet"
   .\lancer_plateforme.ps1
   ```
3. Attendre environ 9 minutes. L'interface s'ouvre sur
   http://localhost:8501, Kibana sur http://localhost:5601.
4. Dans Kibana, si une fenêtre « sécurité » apparaît :
   **Rejeter**.
5. Garder deux onglets : l'interface et le tableau de bord.

## 1. Accueil (1 min)

![Accueil](docs/captures/01_accueil.png)

> **À dire.**
> « Voici la chaîne complète : données, apprentissage,
> interface, stockage Elasticsearch, supervision Kibana. »
>
> « Les deux voyants verts indiquent que les services
> tournent. »
>
> « Le modèle détecte 99,96 % des attaques du jeu de test. »

## 2. Analyser un flux (2 min)

Page **Analyser un flux**.

**Cas 1.** Exemple **HTTPFlood n°1**, bouton **Prédire**.

![Alerte](docs/captures/02_flux_alerte.png)

> **À dire.**
> « Niveau Alerte : probabilité d'attaque de 97 %.
> Le modèle donne aussi le type : HTTPFlood. »

**Cas 2.** Exemple **Benign n°2**, bouton **Prédire**.

![Normal](docs/captures/03_flux_normal.png)

> **À dire.**
> « Flux normal : probabilité d'attaque de 5 %. »
>
> « On peut aussi modifier les valeurs (par exemple `sTtl`)
> et relancer. »

**Cas 3.** Exemple **UDPFlood n°1**, bouton **Prédire**.

> **À dire.**
> « Niveau Suspect : le trafic UDP est signalé *à confirmer*.
> Certaines attaques UDPFlood ressemblent à du trafic UDP
> normal ; le modèle le dit plutôt que de trancher à tort. »

## 3. Analyser un fichier (2 min)

Page **Analyser un fichier**.
Télécharger « 45 flux réels », puis le charger.

![Fichier](docs/captures/04_fichier_resultats.png)

> **À dire.**
> « 45 flux analysés d'un coup : 35 alertes, 7 suspects,
> et 95,6 % de verdicts corrects. »
>
> « Le graphique donne les types d'attaques détectés.
> Le fichier de résultats se télécharge. »

## 4. Surveillance (1 min)

Page **Surveillance**.

![Surveillance](docs/captures/05_surveillance.png)

> **À dire.**
> « Les prédictions précédentes ont été enregistrées dans
> Elasticsearch. Ce tableau est lu directement depuis
> Elasticsearch, pas depuis l'interface. »

## 5. Tableau de bord Kibana (4 min)

### 5a. Résultats du modèle

![Résultats](docs/captures/09_dashboard_resultats.png)

> **À dire, de gauche à droite.**
> « 60 000 flux de test, dont 60,7 % sont des attaques. »
>
> « **99,96 % des attaques sont détectées.** »
>
> « Quand le niveau est *Alerte*, l'alerte est justifiée dans
> 99,99 % des cas. »
>
> « Le graphique de droite compare les niveaux d'alerte
> à la nature réelle des flux. »

### 5b. Matrice de confusion et erreurs

![Erreurs](docs/captures/10_dashboard_erreurs_offset.png)

> **À dire.**
> « La matrice croise la classe réelle et la classe prédite. »
>
> « Seulement 16 attaques sur 36 426 ne sont pas détectées. »
>
> « Les alertes supplémentaires viennent du trafic normal de
> type UDP, proche des attaques UDPFlood : le modèle les
> classe *Suspect*, à confirmer. »

### 5c. Passage à l'échelle (Spark)

![Échelle](docs/captures/11_dashboard_echelle.png)

> **À dire.**
> « Ces mesures viennent d'un autre PC, avec des données
> dupliquées jusqu'à 39 millions de lignes. »
>
> « À 1 million de lignes, scikit-learn est plus rapide.
> Dès 5 millions, Spark est plus rapide. »
>
> « À 39 millions, scikit-learn s'arrête faute de mémoire ;
> Spark termine en 870 secondes avec une mémoire stable
> d'environ 17 Go. C'est l'intérêt de Spark. »
>
> « Le graphique de droite montre la mémoire : celle de
> scikit-learn croît avec les données, celle de Spark reste
> plafonnée. »

### 5d. En direct

![Complet](docs/captures/06_kibana_dashboard.png)

- Refaire une prédiction dans l'interface.
- Le panneau du bas augmente seul en moins de 10 secondes.

Recherches enregistrées (rien à taper) :

- Attaques non détectées :
  http://localhost:5601/app/discover#/view/nidd-s-manquees
- Flux signalés à tort :
  http://localhost:5601/app/discover#/view/nidd-s-fausses

![Discover](docs/captures/07_kibana_manquees.png)

> **À dire.**
> « Un analyste peut ouvrir la liste exacte de ces flux et
> examiner leurs caractéristiques. »

## 6. Modèle et résultats (1 min)

Page **Modèle et résultats**.

![Offset](docs/captures/08_offset_courbe.png)

> **À dire.**
> « `Offset` est la position de l'enregistrement dans le fichier
> de capture, comme un numéro de page. Chaque attaque a été
> capturée dans un fichier distinct : cette variable décrit la
> collecte, pas le trafic. »
>
> « Les premiers notebooks l'utilisaient (F1 = 0,987). Le modèle
> déployé l'écarte, pour que la décision repose uniquement sur
> le trafic. La courbe montre qu'il n'en dépend pas. »
>
> « Le modèle déployé est scikit-learn. Spark sert à l'étude du
> passage à l'échelle. »

## Annexe : lire chaque visualisation Kibana

Chaque panneau est un graphique construit sur un index
Elasticsearch (une table de données).

### Les quatre compteurs du haut

**Flux analysés** (60 000).
Nombre de lignes de l'index des prédictions : le jeu de test.

**Part de flux malveillants** (60,7 %).
Proportion de vraies attaques dans ces flux.

**Attaques détectées** (99,96 %).
Attaques signalées, rapportées à toutes les vraies attaques.
C'est le rappel : 36 410 sur 36 426.

**Fiabilité des alertes** (99,99 %).
Parmi les flux au niveau *Alerte*, part qui sont vraiment
des attaques.

### Répartition des données

**Flux par type d'attaque.**
Barres par type, colorées selon la vraie nature (normal ou
attaque). Montre que le jeu est déséquilibré : beaucoup de
trafic normal et de UDPFlood, très peu d'ICMPFlood.

**Protocoles par type d'attaque.**
Quel protocole (UDP, TCP, ICMP…) utilise chaque type de flux.

### Qualité du modèle

**Niveau d'alerte selon la nature réelle.**
Trois barres : Suspect, Alerte, Normal. Les couleurs donnent
la vraie nature. *Alerte* ne contient presque que des
attaques ; *Normal* ne contient que du trafic normal ;
*Suspect* mélange les deux (UDP à confirmer).

**Matrice de confusion.**
Lignes = réalité, colonnes = prédiction. Plus la case est
foncée, plus elle contient de flux (la couleur ne dit pas
« bon » ou « mauvais »).
Cases utiles : 36 410 attaques détectées, 16 manquées,
13 780 trafic normal signalé, 9 794 normal reconnu.

**Erreurs par type d'attaque.**
Ne montre que les flux mal classés. FP : trafic normal signalé
à tort ; FN : attaque manquée. Les erreurs viennent presque
toutes du trafic normal de type UDP.

### Passage à l'échelle

**Temps d'entraînement** et **Mémoire maximale.**
Comparaison scikit-learn / Spark de 1 à 39 millions de lignes
(mesures faites sur un autre PC). Lire : à 1 million,
scikit-learn est plus rapide ; à partir de 5 millions, Spark
l'est ; à 39 millions, scikit-learn n'a pas de barre (arrêté
faute de mémoire) alors que Spark termine.

### Données et sélection de variables

**Offset médian par type d'attaque.**
Valeur médiane de la position dans le fichier de capture.
Elle diffère fortement d'un type à l'autre : c'est pourquoi
cette variable est écartée du modèle.

**TTL de la source** et **Taille moyenne des paquets.**
Compare, par type d'attaque, les flux réels et les flux
générés par le GAN. Des barres de même hauteur indiquent un
GAN fidèle sur cette variable.

### Supervision en direct

**Prédictions faites dans l'interface.**
Un compteur et un graphique alimentés par l'interface
Streamlit. Se mettent à jour toutes les 10 secondes. Vides
tant qu'aucune prédiction n'a été faite.

## Annexe : les scripts PowerShell

**`installer_elastic.ps1`** : installe Elasticsearch et Kibana
(une seule fois).

**`demarrer_elastic.ps1`** : les démarre et attend qu'ils
répondent (environ 9 minutes).

**`arreter_elastic.ps1`** : les arrête, sans toucher aux
autres programmes.

**`lancer_plateforme.ps1`** : tout enchaîner le jour de la
démonstration (démarrage, chargement des données, tableau de
bord, interface).

## Questions probables

**Quel modèle fait les prédictions ?**
Le modèle scikit-learn (HistGradientBoosting). Aucun modèle
Spark n'est servi.

**Pourquoi utiliser Spark alors ?**
Pour traiter des volumes que scikit-learn ne peut pas charger
en mémoire (benchmark de l'étape 5c).

**Et si Elasticsearch est arrêté ?**
La détection fonctionne ; seule la supervision est absente.

**À quoi sert le niveau « Suspect » ?**
À signaler le trafic UDP qui ressemble à une attaque UDPFlood,
sans affirmer à tort que c'en est une.

## Après la démo

```powershell
.\elastic\arreter_elastic.ps1
```

puis Ctrl+C dans la fenêtre de l'interface.

## Dépannage

**Kibana « n'est pas prêt ».**
Attendre : environ 9 minutes au démarrage.

**Voyant rouge dans l'interface.**
Relancer `.\elastic\demarrer_elastic.ps1`.

**Tableau de bord vide.**
```powershell
.\venv\Scripts\python.exe elastic\indexer.py
.\venv\Scripts\python.exe elastic\kibana_setup.py
```

**Streamlit demande « Email: ».**
Appuyer sur Entrée.
