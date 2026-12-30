# Démonstration de la plateforme (≈ 10 minutes)

**L'idée en une phrase :** un opérateur 5G reçoit du trafic ; la plateforme dit si chaque flux est malveillant, garde la trace de chaque décision, et un tableau de bord permet de tout superviser.

**Le parcours :** 6 étapes, toujours dans le même ordre : *comprendre → tester un flux → tester un fichier → voir la trace → superviser → être honnête sur les limites.*

## Avant la démo (15 minutes avant)

1. Fermer Jupyter et tout Spark (ils prennent la mémoire dont Elasticsearch a besoin).
2. Dans PowerShell :
   ```powershell
   cd "C:\Users\MSI\Desktop\3ATEL\BIG data\projet"
   .\lancer_plateforme.ps1
   ```
   Compter environ 9 minutes. L'interface s'ouvre sur http://localhost:8501 et Kibana sur http://localhost:5601.
3. Si Kibana affiche une fenêtre « Vos données ne sont pas sécurisées » : cliquer **Rejeter**.
4. Garder deux onglets ouverts : l'interface (8501) et le tableau de bord Kibana (5601).

## Étape 1 : Comprendre (1 min), page « Accueil »

![Accueil](docs/captures/01_accueil.png)

**À dire :** « Voici la chaîne complète : les données 5G-NIDD, l'apprentissage avec scikit-learn et Spark, cette interface, puis Elasticsearch et Kibana pour la supervision. Les deux voyants verts montrent que les services tournent. Le modèle détecte 94 % des attaques. »

## Étape 2 : Tester un flux (2 min), page « Analyser un flux »

**Cas 1 : une attaque.** Choisir **HTTPFlood n°1**, cliquer **Prédire**.

![Alerte](docs/captures/02_flux_alerte.png)

**À dire :** « Le modèle donne une probabilité d'attaque proche de 100 % et reconnaît le type : HTTPFlood. »

**Cas 2 : un flux normal.** Choisir **Benign n°2**, cliquer **Prédire**.

![Normal](docs/captures/03_flux_normal.png)

**À dire :** « Ici la probabilité est proche de 0 % : trafic normal. L'utilisateur peut aussi modifier les valeurs lui-même, par exemple `sTtl`, et relancer. »

*À éviter en direct, sauf pour montrer les limites : Benign n°1 (fausse alarme à 60 %) et les exemples UDPFlood (60 %, à la limite).*

## Étape 3 : Tester un fichier (2 min), page « Analyser un fichier »

Télécharger « 45 flux réels », puis le charger.

![Résultats du fichier](docs/captures/04_fichier_resultats.png)

**À dire :** « 45 flux analysés d'un coup : 41 alertes, 42 verdicts corrects sur 45 (93 %). On peut télécharger les résultats. »

*Variante GAN :* charger « 180 flux synthétiques » : seulement 118 verdicts corrects sur 180 (66 %). **À dire :** « Les données générées par le GAN servent à tester la plateforme, mais elles sont moins bien classées que les vraies : on ne peut pas remplacer les vraies données. »

## Étape 4 : Voir la trace (2 min), page « Surveillance »

![Surveillance](docs/captures/05_surveillance.png)

**À dire :** « Chaque prédiction des étapes 2 et 3 a été enregistrée dans Elasticsearch. Ce tableau est lu directement depuis Elasticsearch, pas depuis l'interface. »

## Étape 5 : Superviser (2 min), Kibana

![Tableau de bord Kibana](docs/captures/06_kibana_dashboard.png)

**À dire :** « En haut : les chiffres clés (60 000 flux de test, 94 % d'attaques détectées). Au milieu : la matrice de confusion et les erreurs par type d'attaque. En bas : les prédictions faites dans l'interface. »

**Moment fort :** refaire une prédiction dans l'interface : la barre du bas augmente toute seule en moins de 10 secondes.

**Chercher les erreurs** (liens directs, rien à taper) :
- Attaques manquées : http://localhost:5601/app/discover#/view/nidd-s-manquees
- Fausses alarmes : http://localhost:5601/app/discover#/view/nidd-s-fausses

![Attaques manquées](docs/captures/07_kibana_manquees.png)

## Étape 6 : Être honnête sur les limites (1 min), page « Modèle et Offset »

![Courbe Offset](docs/captures/08_offset_courbe.png)

**À dire :** « `Offset` est le numéro de page de l'enregistrement dans le fichier de capture : il trahit le type d'attaque. Un modèle qui l'utilise atteint 0,987 mais triche : en changeant seulement ce numéro, une vraie attaque passe de "certaine" à "normale". Nous l'avons retiré : le score baisse à 0,83, mais c'est le vrai niveau. »

**Limites à reconnaître :** environ la moitié du trafic normal déclenche une fausse alerte ; certaines UDPFlood sont manquées.

## Questions probables

- **Pourquoi pas Spark dans l'interface ?** Le modèle final est scikit-learn : à 300 000 lignes il est plus rapide (9,6 s contre 17,1 s). Spark montre le passage à l'échelle (semaine 3).
- **Pourquoi autant de fausses alarmes ?** Sans `Offset`, certaines attaques ressemblent au trafic normal ; le modèle privilégie la détection.
- **Et si Elasticsearch est arrêté ?** La détection marche toujours ; seuls l'historique et la surveillance sont indisponibles.

## Après la démo

```powershell
.\elastic\arreter_elastic.ps1
```
puis Ctrl+C dans la fenêtre de l'interface.

## Dépannage

| Problème | Solution |
|---|---|
| Kibana « n'est pas prêt » | Attendre : environ 9 minutes au premier démarrage. |
| Voyant rouge dans l'interface | Relancer `.\elastic\demarrer_elastic.ps1`. |
| Tableau de bord vide | `python elastic\indexer.py` puis `python elastic\kibana_setup.py`. |
| Streamlit demande « Email: » | Appuyer sur Entrée. |
