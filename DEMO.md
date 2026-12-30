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
6. Modèle et résultats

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

![Accueil](docs/capture2/1.png)

> **À dire.**
> « Voici la chaîne complète en six étapes : données,
> apprentissage, données synthétiques, détection, stockage
> Elasticsearch, supervision Kibana. »
>
> « Les deux voyants verts, à gauche, indiquent qu'Elasticsearch
> et Kibana tournent. »
>
> « Quatre chiffres : F1 de 0,84, 99,96 % des attaques
> détectées, 99,99 % de fiabilité des alertes, sur 60 000 flux
> de test. »

## 2. Analyser un flux (3 min)

Page **Analyser un flux**.

![Formulaire](docs/capture2/2.png)

> **À dire.**
> « L'utilisateur part d'un exemple réel du jeu de test, ou
> saisit lui-même les attributs : protocole, état, TTL, taille
> des paquets, octets, débit… Les cases vides signifient
> *non mesuré*. Le bouton **Prédire** lance le modèle. »

**Cas 1 : un flux normal.**

![Normal](docs/capture2/3.png)

> **À dire.**
> « Probabilité d'attaque de 5,2 % : verdict **NORMAL**.
> L'étiquette réelle, en dessous, confirme : Benign. »

**Cas 2 : trafic UDP à confirmer.**

![Suspect](docs/capture2/4.png)

> **À dire.**
> « Ici le verdict est **SUSPECT** (61 %) : le modèle signale
> du trafic UDP *à confirmer*. »
>
> « Regardez les valeurs : TTL 63, paquets de 42 octets,
> 42 octets envoyés. Ce sont **exactement les mêmes valeurs**
> que le flux normal montré à l'écran précédent, alors que
> celui-ci est une vraie attaque UDPFlood. Aucune variable ne
> les distingue : le modèle ne tranche pas, il demande une
> vérification. »

## 3. Analyser un fichier (2 min)

Page **Analyser un fichier**.

![Page fichier](docs/capture2/5.png)

> **À dire.**
> « On peut charger un fichier CSV au même format que le
> dataset. Deux exemples sont proposés au téléchargement :
> 180 flux synthétiques générés par le GAN, et 45 flux réels. »

**Fichier de 45 flux réels** : 45 analysés, 35 alertes, 7 suspects,
95,6 % de verdicts corrects.

**Fichier de 180 flux synthétiques :**

![Résultat fichier](docs/capture2/6.png)

> **À dire.**
> « 180 flux analysés : 66 alertes, 19 suspects, 53,9 % de
> verdicts corrects. Les flux synthétiques sont moins bien
> classés que les vrais : un classifieur les distingue des vrais
> flux sans difficulté. Ils servent à tester la plateforme,
> pas à remplacer des données réelles. »
>
> « Le graphique donne les types d'attaques détectés. Les
> résultats se téléchargent. »

## 4. Surveillance (1 min)

Page **Surveillance**.

![Surveillance](docs/capture2/7.png)

> **À dire.**
> « Chaque prédiction faite à l'écran est enregistrée dans
> Elasticsearch. Ce tableau est lu **directement dans
> Elasticsearch**, pas dans l'interface. »
>
> « On retrouve nos essais : le fichier (180 flux), un flux
> normal, deux flux suspects, avec leur probabilité, leur type
> et leur niveau. »
>
> « En bas, le tableau de bord Kibana est intégré à la page et
> se rafraîchit toutes les 10 secondes. »

## 5. Tableau de bord Kibana (4 min)

### 5a. Résultats du modèle

![Résultats](docs/capture2/9.png)

> **À dire.**
> « 60 000 flux de test, dont 60,7 % d'attaques. »
>
> « **99,96 % des attaques sont détectées.** Quand le niveau est
> *Alerte*, l'alerte est justifiée dans 99,99 % des cas. »
>
> « À gauche : beaucoup de trafic normal et de UDPFlood, très
> peu d'ICMPFlood. À droite : les trois niveaux. *Alerte* ne
> contient que des attaques, *Normal* que du trafic normal,
> *Suspect* mélange les deux. »

### 5b. Matrice de confusion et erreurs

![Matrice](docs/capture2/10.png)

> **À dire.**
> « Lignes : la réalité. Colonnes : la prédiction. Plus la case
> est foncée, plus elle contient de flux. »
>
> « 36 410 attaques détectées, **16 manquées** seulement.
> 9 794 flux normaux reconnus, 13 780 flux normaux signalés. »
>
> « Ces 13 780 flux sont du trafic UDP qui ressemble à
> UDPFlood : ils sont classés *Suspect*, à confirmer. À droite,
> les erreurs viennent presque toutes du trafic normal. »

### 5c. Passage à l'échelle (Spark)

![Benchmark](docs/capture2/11.png)

> **À dire.**
> « Ces mesures viennent d'un autre PC, avec des données
> dupliquées jusqu'à 39 millions de lignes. »
>
> « À 1 million de lignes, scikit-learn est plus rapide. À partir
> de 5 millions, Spark l'est. À 39 millions, scikit-learn n'a plus
> de barre : il a été arrêté faute de mémoire. Spark termine en
> 870 secondes. »
>
> « À droite : la mémoire de scikit-learn croît avec les données
> (jusqu'à 23,6 Go) alors que celle de Spark reste autour de
> 17 Go. C'est l'intérêt de Spark. »

### 5d. Flux réels et flux synthétiques

![Réel et synthétique](docs/capture2/12.png)

> **À dire.**
> « Pour chaque type d'attaque : barre foncée = flux réels, barre
> claire = flux du GAN. À gauche, le TTL est reproduit presque
> à l'identique. À droite, la taille des paquets est parfois bien
> plus faible dans les données synthétiques (par exemple
> 74 octets contre 42) : le GAN est imparfait. »

### 5e. Supervision en direct

![Direct](docs/capture2/13.png)

> **À dire.**
> « Ce panneau est alimenté par l'interface : 4 prédictions,
> réparties par niveau (Suspect, Fichier, Normal). Il se met à
> jour tout seul toutes les 10 secondes. »

Moment fort : refaire une prédiction dans l'interface et
regarder le compteur augmenter sans rien recharger.

### 5f. Explorer les erreurs (Discover)

Deux recherches enregistrées, sans rien à taper :

- http://localhost:5601/app/discover#/view/nidd-s-manquees
- http://localhost:5601/app/discover#/view/nidd-s-fausses

**Attaques manquées : 16 flux.**

![Manquées](docs/capture2/14.png)

> **À dire.**
> « Ce sont les 16 attaques non détectées. Toutes sont des
> UDPFlood, avec une probabilité de 0,49 : **juste sous le
> seuil de 0,5**. Elles étaient à la limite de l'alerte. »

**Fausses alarmes : 13 780 flux.**

![Fausses alarmes](docs/capture2/15.png)

> **À dire.**
> « Ce sont des flux normaux (Benign) classés *Suspect* : UDP,
> TTL 63, petits paquets, avec une probabilité de 0,52 à 0,65.
> Un analyste voit exactement quels flux demandent une
> vérification. »

## 6. Modèle et résultats (1 min)

Page **Modèle et résultats**.

![Modèle](docs/capture2/8.png)

> **À dire.**
> « Le modèle déployé : HistGradientBoosting (scikit-learn),
> 9 classes, entraîné sur 1,1 million de flux, évalué sur 60 000
> flux jamais vus. »
>
> « `Offset` est la position de l'enregistrement dans le
> fichier de capture, comme un numéro de page. Chaque attaque a
> été capturée dans un fichier distinct : cette variable décrit
> la collecte, pas le trafic. »
>
> « Le tableau montre la valeur médiane : 19,7 millions pour le
> trafic normal, 10,2 pour UDPFlood, 8,3 pour HTTPFlood, moins
> de 3 pour les autres. Les premiers notebooks l'utilisaient
> (F1 = 0,987) ; le modèle déployé l'écarte pour que la
> décision repose uniquement sur le trafic. »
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
Un compteur et un graphique par niveau, alimentés par
l'interface Streamlit. Mise à jour toutes les 10 secondes.
Le compteur affiche 0 tant qu'aucune prédiction n'a été faite.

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
