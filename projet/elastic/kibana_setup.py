"""Crée les vues de données et le dashboard Kibana (semaine 7), puis les exporte.

Utilisation :  python elastic\\kibana_setup.py
Prérequis   :  Elasticsearch et Kibana démarrés, indexer.py déjà exécuté.
Fichier produit : elastic\\dashboard.ndjson (réimportable dans Kibana :
Stack Management > Saved Objects > Import).
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

KB = "http://127.0.0.1:5601"
ICI = Path(__file__).resolve().parent

VUES = {  # id -> (titre, motif d'index)
    "nidd-predictions": ("Prédictions du modèle (test)", "nidd-predictions"),
    "nidd-resultats": ("Comparaison scikit-learn / Spark", "nidd-resultats"),
    "nidd-synthetique": ("Flux réels et synthétiques (GAN)", "nidd-synthetique"),
    "nidd-interface": ("Historique de l'interface", "nidd-interface"),
    "nidd-benchmark": ("Passage à l'échelle (benchmark)", "nidd-benchmark"),
}


def appel(methode, chemin, corps=None, brut=None, entetes=None):
    h = {"kbn-xsrf": "true"}
    h.update(entetes or {})
    data = brut
    if corps is not None:
        data = json.dumps(corps).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(KB + chemin, data, h, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"{methode} {chemin} -> {e.code} {e.read().decode()[:800]}")


# ------------------------------------------------------------------ briques Lens
def col_count(label="Nombre de flux"):
    return {"label": label, "dataType": "number", "operationType": "count", "isBucketed": False,
            "scale": "ratio", "sourceField": "___records___", "customLabel": True, "params": {"emptyAsNull": True}}


def col_terms(champ, ordre_col, taille=10, label=None, alpha=False):
    return {"label": label or champ, "dataType": "string", "operationType": "terms", "scale": "ordinal",
            "sourceField": champ, "isBucketed": True, "customLabel": True,
            "params": {"size": taille,
                       "orderBy": {"type": "alphabetical", "fallback": True} if alpha
                       else {"type": "column", "columnId": ordre_col},
                       "orderDirection": "asc" if alpha else "desc", "otherBucket": True, "missingBucket": False,
                       "parentFormat": {"id": "terms"}}}


def col_stat(op, champ, label):
    return {"label": label, "dataType": "number", "operationType": op, "sourceField": champ,
            "isBucketed": False, "scale": "ratio", "customLabel": True, "params": {"emptyAsNull": True}}


def col_formule(formule, label, decimales=1):
    return {"label": label, "dataType": "number", "operationType": "formula", "isBucketed": False,
            "scale": "ratio", "customLabel": True,
            "params": {"formula": formule, "isFormulaBroken": False,
                       "format": {"id": "percent", "params": {"decimals": decimales}}},
            "references": []}


def lens(id_, titre, vue, type_vis, vis, colonnes, ordre, filtre="", extra_cols=None):
    couche = {"columns": colonnes, "columnOrder": ordre, "incompleteColumns": {}, "sampling": 1}
    return {
        "type": "lens", "id": id_,
        "attributes": {
            "title": titre, "description": "", "visualizationType": type_vis,
            "state": {
                "visualization": vis,
                "query": {"query": filtre, "language": "kuery"}, "filters": [],
                "datasourceStates": {"formBased": {"layers": {"l1": couche}},
                                     "indexpattern": {"layers": {}}, "textBased": {"layers": {}}},
                "internalReferences": [], "adHocDataViews": {}},
        },
        "references": [{"type": "index-pattern", "id": vue, "name": "indexpattern-datasource-layer-l1"}],
        "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "8.9.0",
    }


def metrique(id_, titre, vue, formule, filtre="", sous_titre=None):
    return lens(id_, titre, vue, "lnsMetric",
                {"layerId": "l1", "layerType": "data", "metricAccessor": "m",
                 **({"subtitle": sous_titre} if sous_titre else {})},
                {"m": formule}, ["m"], filtre)


def barres(id_, titre, vue, x, y_col, y_label, serie=None, type_="bar_stacked", taille=10, filtre="",
           horizontal=False, alpha=False, x_label=None):
    cols = {"x": col_terms(x, "y", taille, x_label, alpha), "y": y_col}
    ordre = ["x", "y"]
    couche = {"layerId": "l1", "accessors": ["y"], "position": "top", "seriesType": type_,
              "showGridlines": False, "layerType": "data", "xAccessor": "x"}
    if serie:
        cols["s"] = col_terms(serie, "y", 5)
        couche["splitAccessor"] = "s"
        ordre = ["x", "s", "y"]
    vis = {"legend": {"isVisible": True, "position": "right"}, "valueLabels": "hide",
           "preferredSeriesType": type_, "layers": [couche], "yTitle": y_label,
           "labelsOrientation": {"x": -45, "yLeft": 0, "yRight": 0},
           "axisTitlesVisibilitySettings": {"x": False, "yLeft": True, "yRight": False}}
    return lens(id_, titre, vue, "lnsXY", vis, cols, ordre, filtre)


def heatmap(id_, titre, vue, x, y, filtre="", lx=None, ly=None):
    cols = {"x": col_terms(x, "v", 10, lx), "y": col_terms(y, "v", 10, ly), "v": col_count()}
    vis = {"layerId": "l1", "layerType": "data", "shape": "heatmap", "xAccessor": "x", "yAccessor": "y",
           "valueAccessor": "v",
           "gridConfig": {"type": "heatmap_grid", "isCellLabelVisible": True, "isYAxisLabelVisible": True,
                          "isXAxisLabelVisible": True, "isYAxisTitleVisible": True, "isXAxisTitleVisible": True},
           "legend": {"isVisible": True, "position": "right", "type": "heatmap_legend"}}
    return lens(id_, titre, vue, "lnsHeatmap", vis, cols, ["x", "y", "v"], filtre)


def tableau(id_, titre, vue, colonnes, ordre, filtre=""):
    vis = {"layerId": "l1", "layerType": "data", "columns": [{"columnId": c} for c in ordre]}
    return lens(id_, titre, vue, "lnsDatatable", vis, colonnes, ordre, filtre)


def objets():
    P, S, R = "nidd-predictions", "nidd-synthetique", "nidd-resultats"
    vis = [
        metrique("nidd-m-total", "Flux analysés", P, col_count("Flux analysés")),
        metrique("nidd-m-malveillants", "Part de flux malveillants", P,
                 col_formule("count(kql='label_reel : \"Malicious\"') / count()", "% malveillants")),
        metrique("nidd-m-rappel", "Attaques détectées", P,
                 col_formule("count(kql='resultat : \"VP\"') / count(kql='label_reel : \"Malicious\"')",
                             "% d'attaques détectées", 2)),
        metrique("nidd-m-precision", "Fiabilité des alertes (hors UDP)", P,
                 col_formule("count(kql='niveau : \"Alerte\" and label_reel : \"Malicious\"') / "
                             "count(kql='niveau : \"Alerte\"')", "% d'alertes justifiées", 2)),
        barres("nidd-types", "Flux par type d'attaque", P, "attack_type", col_count(), "Flux",
               serie="label_reel", taille=9),
        barres("nidd-niveaux", "Niveau d'alerte selon la nature réelle du flux", P, "niveau",
               col_count(), "Flux", serie="label_reel", taille=3),
        barres("nidd-bench-temps", "Temps d'entraînement selon la taille des données (scikit-learn arrêté à 38,9 M)",
               "nidd-benchmark", "taille", col_stat("sum", "temps_entrainement_s", "Secondes"), "Secondes",
               serie="moteur", type_="bar", taille=6, alpha=True, x_label="Lignes d'entraînement"),
        barres("nidd-bench-ram", "Mémoire maximale utilisée (Go)", "nidd-benchmark", "taille",
               col_stat("sum", "ram_max_go", "Go"), "Go", serie="moteur", type_="bar", taille=6, alpha=True,
               x_label="Lignes d'entraînement"),
        barres("nidd-erreurs", "Erreurs par type d'attaque (FN = attaque manquée, FP = fausse alarme)",
               P, "attack_type", col_count("Flux mal classés"), "Flux mal classés", serie="resultat",
               taille=9, filtre='correct : "non"'),
        heatmap("nidd-confusion", "Matrice de confusion (réel / prédit)", P, "prediction", "label_reel",
                lx="Classe prédite", ly="Classe réelle"),
        barres("nidd-offset", "Offset médian par type d'attaque (variable écartée : position dans le fichier de capture)", P, "attack_type",
               col_stat("median", "Offset", "Offset médian"), "Offset médian", type_="bar", taille=9),
        barres("nidd-proto", "Protocoles par type d'attaque", P, "attack_type", col_count(), "Flux",
               serie="Proto", taille=9),
        barres("nidd-ttl", "TTL de la source : réel et synthétique (valeur médiane par type)", S, "attack_type",
               col_stat("median", "sTtl", "sTtl médian"), "sTtl médian", serie="source", type_="bar", taille=9),
        barres("nidd-taille", "Taille moyenne des paquets : réel et synthétique (médiane)", S, "attack_type",
               col_stat("median", "sMeanPktSz", "Taille médiane"), "Octets", serie="source", type_="bar", taille=9),
        metrique("nidd-m-historique", "Prédictions faites dans l'interface", "nidd-interface",
                 col_count("Prédictions")),
        barres("nidd-historique", "Prédictions faites dans l'interface", "nidd-interface", "niveau",
               col_count("Prédictions"), "Prédictions", serie="source", taille=3),
    ]
    return vis


# ------------------------------------------------------------------ dashboard
DISPOSITION = [  # (id lens, x, y, largeur, hauteur)
    ("nidd-m-total", 0, 0, 12, 7), ("nidd-m-malveillants", 12, 0, 12, 7),
    ("nidd-m-rappel", 24, 0, 12, 7), ("nidd-m-precision", 36, 0, 12, 7),
    ("nidd-types", 0, 7, 24, 14), ("nidd-niveaux", 24, 7, 24, 14),
    ("nidd-confusion", 0, 21, 24, 14), ("nidd-erreurs", 24, 21, 24, 14),
    ("nidd-bench-temps", 0, 35, 24, 14), ("nidd-bench-ram", 24, 35, 24, 14),
    ("nidd-offset", 0, 49, 24, 14), ("nidd-proto", 24, 49, 24, 14),
    ("nidd-ttl", 0, 63, 24, 14), ("nidd-taille", 24, 63, 24, 14),
    ("nidd-m-historique", 0, 77, 12, 12), ("nidd-historique", 12, 77, 36, 12),
]


def recherche(id_, titre, vue, requete, colonnes):
    return {"type": "search", "id": id_,
            "attributes": {"title": titre, "description": "", "columns": colonnes,
                           "sort": [], "grid": {}, "hideChart": False,
                           "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(
                               {"query": {"query": requete, "language": "kuery"}, "filter": [],
                                "indexRefName": "kibanaSavedObjectMeta.searchSourceJSON.index"})}},
            "references": [{"type": "index-pattern", "id": vue,
                            "name": "kibanaSavedObjectMeta.searchSourceJSON.index"}],
            "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "10.5.0"}


RECHERCHES = [
    recherche("nidd-s-manquees", "Attaques manquées (faux négatifs)", "nidd-predictions",
              'resultat : "FN"', ["attack_type", "proba_attaque", "niveau", "type_predit", "Proto", "State", "sTtl", "sMeanPktSz"]),
    recherche("nidd-s-fausses", "Fausses alarmes (faux positifs)", "nidd-predictions",
              'resultat : "FP"', ["attack_type", "proba_attaque", "niveau", "type_predit", "Proto", "State", "sTtl", "sMeanPktSz"]),
    recherche("nidd-s-interface", "Historique de l'interface", "nidd-interface", "",
              ["niveau", "proba_attaque", "type_predit", "source", "exemple_depart", "Proto", "n_flux", "n_malveillants"]),
]


def dashboard():
    panneaux, refs = [], []
    for i, (id_, x, y, w, h) in enumerate(DISPOSITION):
        panneaux.append({"version": "9.5.9", "type": "lens", "gridData": {"x": x, "y": y, "w": w, "h": h, "i": str(i)},
                         "panelIndex": str(i), "embeddableConfig": {"enhancements": {}}, "panelRefName": f"panel_{i}"})
        refs.append({"name": f"panel_{i}", "type": "lens", "id": id_})
    return {"type": "dashboard", "id": "nidd-dashboard",
            "attributes": {"title": "Détection d'intrusions 5G-NIDD", "description": "Résultats du projet Big Data 3TEL",
                           "hits": 0, "timeRestore": True, "timeFrom": "now-5y", "timeTo": "now", "refreshInterval": {"pause": False, "value": 10000}, "version": 1,
                           "optionsJSON": json.dumps({"useMargins": True, "syncColors": False, "syncCursor": True,
                                                       "syncTooltips": False, "hidePanelTitles": False}),
                           "panelsJSON": json.dumps(panneaux),
                           "kibanaSavedObjectMeta": {"searchSourceJSON": json.dumps(
                               {"query": {"query": "", "language": "kuery"}, "filter": []})}},
            "references": refs, "coreMigrationVersion": "8.8.0", "typeMigrationVersion": "10.2.0"}


def importer(liste):
    corps = "\n".join(json.dumps(o, ensure_ascii=False) for o in liste).encode("utf-8")
    (ICI / "dashboard.ndjson").write_bytes(corps + b"\n")
    sep = "----nidd"
    multi = (f"--{sep}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"d.ndjson\"\r\n"
             f"Content-Type: application/ndjson\r\n\r\n").encode() + corps + f"\r\n--{sep}--\r\n".encode()
    r = appel("POST", "/api/saved_objects/_import?overwrite=true", brut=multi,
              entetes={"Content-Type": f"multipart/form-data; boundary={sep}"})
    print("Import :", "succès" if r.get("success") else "ÉCHEC", "-", r.get("successCount"), "objets")
    for e in r.get("errors", []):
        print("  erreur :", e.get("id"), e.get("error"))
    if not r.get("success"):
        sys.exit(1)


def main():
    if appel("GET", "/api/status").get("status", {}).get("overall", {}).get("level") not in ("available", None):
        sys.exit("Kibana n'est pas disponible")
    for id_, (titre, motif) in VUES.items():   # pas de champ temps : pas de filtre « 15 dernières minutes »
        corps = {"data_view": {"id": id_, "title": motif, "name": titre}, "override": True}
        if id_ == "nidd-interface":
            corps["data_view"]["timeFieldName"] = "@timestamp"
        appel("POST", "/api/data_views/data_view", corps)
    print(len(VUES), "vues de données créées")
    importer(objets() + RECHERCHES + [dashboard()])
    print("Dashboard : http://localhost:5601/app/dashboards#/view/nidd-dashboard?_g=(time:(from:now-5y,to:now))")


if __name__ == "__main__":
    main()
