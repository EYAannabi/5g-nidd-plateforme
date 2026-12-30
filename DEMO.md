# Démonstration : de la capture réseau à la supervision (≈ 10 minutes)

Fil rouge : *« Un opérateur 5G reçoit du trafic ; la plateforme dit s'il est malveillant, garde la trace de chaque décision, et un tableau de bord permet de superviser le tout. »*

## Avant la démo (15 minutes avant)

1. Fermer Jupyter et tout Spark (ils consomment la RAM dont Elasticsearch a besoin).
2. Ouvrir PowerShell, puis :
   ```powershell
   cd "C:\Users\MSI\Desktop\3ATEL\BIG data\projet"
   .\lancer_plateforme.ps1
   ```
   Environ 9 minutes : Elasticsearch, Kibana, chargement des données, puis l'interface s'ouvre sur http://localhost:8501.
3. Dans Kibana, si une fenêtre « sécurité » apparaît : **Rejeter**.
4. Ouvrir deux onglets : l'interface (8501) et le tableau de bord Kibana (5601, il se met à jour tout seul toutes les 10 secondes).

## Déroulé

### 1. Accueil (1 min)
Page **Accueil** : montrer la chaîne en 6 étapes, les voyants verts Elasticsearch et Kibana dans la barre latérale, et les chiffres du modèle (F1 0,83 ; 94 % des attaques détectées).

### 2. Analyser un flux (2 min)
Page **Analyser un flux**.
- Exemple **HTTPFlood n°1** → **Prédire** : ALERTE, probabilité ≈ 100 %, type le plus probable : HTTPFlood.
- Exemple **Benign n°2** → **Prédire** : NORMAL, probabilité ≈ 0 %.
- Modifier une valeur (par exemple `sTtl`) et re-prédire, pour montrer que l'utilisateur choisit les attributs.
- À dire : l'étiquette réelle s'affiche pour comparer ; la note sous le résultat annonce les limites du modèle.

À éviter en direct : « Benign n°1 » (fausse alarme à 60 %) et les exemples UDPFlood (60 %, à la limite). On peut au contraire les montrer volontairement pour illustrer les limites.

### 3. Analyser un fichier (2 min)
Page **Analyser un fichier** → télécharger « 45 flux réels » puis le charger.
- Résultat attendu : 45 flux analysés, 41 alertes, 93,3 % de verdicts corrects (42 sur 45).
- Montrer le graphique des types d'attaques et le téléchargement du fichier de résultats.
- Variante GAN : charger « 180 flux synthétiques » (générés par CTGAN) : 114 alertes, 118 verdicts corrects sur 180 (66 %). Les flux synthétiques sont moins bien classés que les vrais : ils servent à tester la plateforme, pas à la remplacer.

### 4. Surveillance (2 min)
Page **Surveillance** : les prédictions des étapes 2 et 3 apparaissent dans le tableau (elles viennent d'Elasticsearch, pas de l'interface). Le compteur augmente à chaque prédiction.
Montrer l'aperçu Kibana intégré, ou le bouton « Ouvrir le tableau de bord Kibana ».

### 5. Tableau de bord Kibana (2 min)
- Haut : flux analysés, part de flux malveillants, exactitude, attaques détectées.
- Types d'attaques, matrice de confusion, erreurs par type (FN = attaque manquée, FP = fausse alarme).
- En bas : « Prédictions faites dans l'interface » : refaire une prédiction dans l'interface et voir la barre monter sans rien recharger (≤ 10 s).
- Recherches enregistrées (aucune requête à taper), à ouvrir par lien direct :
  - Attaques manquées : http://localhost:5601/app/discover#/view/nidd-s-manquees
  - Fausses alarmes : http://localhost:5601/app/discover#/view/nidd-s-fausses
  - Historique de l'interface : http://localhost:5601/app/discover#/view/nidd-s-interface
  - Sinon, dans Discover (vue « Prédictions du modèle (test) »), taper seulement `resultat : "FN"` (ou `"FP"`), sans préfixe.

### 6. Modèle et Offset (1 min)
Page **Modèle et Offset** : expliquer le piège `Offset` (le numéro de page du fichier de capture), montrer la courbe : l'ancien modèle bascule de « attaque » à « normal » en changeant seulement ce numéro, le modèle officiel ne bouge pas. Conclure sur le prix de l'honnêteté : F1 0,987 → 0,831.

## Questions probables

- **Pourquoi pas Spark pour l'interface ?** Le modèle final est scikit-learn : à 300 000 lignes il est plus rapide (9,6 s contre 17,1 s). Spark est dans le projet pour montrer le passage à l'échelle (semaine 3).
- **Pourquoi autant de fausses alarmes ?** Sans `Offset`, certaines attaques (UDPFlood) ressemblent au trafic normal. Le modèle privilégie la détection (94 %).
- **Et si Elasticsearch est arrêté ?** La détection fonctionne toujours ; seuls l'historique et la surveillance sont indisponibles.

## Après la démo

```powershell
.\elastic\arreter_elastic.ps1
```
(et Ctrl+C dans la fenêtre de l'interface).

## Dépannage

| Problème | Solution |
|---|---|
| Kibana « n'est pas prêt » | Attendre : le premier démarrage de la session prend ≈ 9 minutes. |
| Voyant rouge dans l'interface | Le service n'est pas démarré : relancer `.\elastic\demarrer_elastic.ps1`. |
| Tableau de bord vide | `python elastic\indexer.py` puis `python elastic\kibana_setup.py`. |
| Streamlit demande un « Email: » | Appuyer sur Entrée (ne se produit plus avec la configuration du dépôt). |
