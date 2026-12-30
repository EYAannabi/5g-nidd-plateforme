"""Envoie les résultats du projet vers Elasticsearch (semaine 5).

Utilisation (depuis le dossier projet, environnement venv activé) :
    python elastic\\indexer.py

Index créés (supprimés puis recréés à chaque exécution) :
    nidd-predictions   60 000 flux du jeu de test + prédictions du modèle officiel (sans Offset)
    nidd-resultats     comparaison scikit-learn / Spark (semaine 3)
    nidd-benchmark     passage à l'échelle scikit-learn / Spark (de 1 à 39 millions de lignes)
    nidd-synthetique   flux réels et flux générés par le GAN
    nidd-interface     (vide) historique des prédictions faites dans l'interface
"""
import argparse
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from elasticsearch import Elasticsearch, helpers

PROJET = Path(__file__).resolve().parent.parent
CAT = ["Proto", "State", "Cause", "sDSb", "dDSb"]
KEYWORDS = CAT + ["label_reel", "label_predit", "attack_type", "source", "modele", "moteur",
                  "prediction", "type_predit", "resultat", "correct", "taille", "statut", "niveau"]


def mapping(df):
    props = {}
    for c in df.columns:
        props[c] = {"type": "keyword"} if c in KEYWORDS else {"type": "float"}
    return {"properties": props}


def envoyer(es, index, df, extra_props=None):
    m = mapping(df)
    if extra_props:
        m["properties"].update(extra_props)
    if es.indices.exists(index=index):
        es.indices.delete(index=index)
    es.indices.create(index=index, mappings=m,
                      settings={"number_of_shards": 1, "number_of_replicas": 0})

    def docs():
        for rec in df.to_dict("records"):
            # NaN n'est pas du JSON valide : on omet simplement le champ
            yield {"_index": index,
                   "_source": {k: v for k, v in rec.items() if not (isinstance(v, float) and np.isnan(v))}}

    ok, erreurs = helpers.bulk(es.options(request_timeout=120), docs(), chunk_size=2000, raise_on_error=False,
                               stats_only=True)
    es.indices.refresh(index=index)
    n = es.count(index=index)["count"]
    print(f"{index:<18} {ok:>7,} envoyés, {erreurs} erreurs, {n:>7,} dans l'index (CSV : {len(df):,})")
    if erreurs or n != len(df):
        sys.exit(f"Écart détecté pour {index}")


def verdict(vrai, pred):
    return np.select([(vrai == "Malicious") & (pred == "Malicious"),
                      (vrai == "Benign") & (pred == "Benign"),
                      (vrai == "Benign") & (pred == "Malicious")],
                     ["VP", "VN", "FP"], default="FN")


def scorer(modele, d):
    X = d[list(modele.feature_names_in_)].copy()
    X[CAT] = X[CAT].fillna("missing").astype(str)
    pr = modele.predict_proba(X)               # modèle à 9 classes (Benign + 8 attaques)
    cl = list(modele.classes_)
    i0 = cl.index("Benign")
    p = 1 - pr[:, i0]                          # probabilité d'attaque = 1 - P(Benign)
    att = np.delete(pr, i0, axis=1)            # type d'attaque le plus probable (hors Benign)
    type_att = np.delete(np.array(cl), i0)[att.argmax(axis=1)]
    return p, np.where(p >= 0.5, "Malicious", "Benign"), type_att


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:9200")
    es = Elasticsearch(ap.parse_args().url, request_timeout=60)
    if not es.ping():
        sys.exit("Elasticsearch ne répond pas : lancez d'abord elastic\\demarrer_elastic.ps1")
    print("Elasticsearch", es.info()["version"]["number"], "| santé :", es.cluster.health()["status"])

    # ---- 1. prédictions du jeu de test (semaine 1) ---------------------------------
    d = pd.read_csv(PROJET / "predictions_rf.csv", dtype={c: str for c in CAT}, low_memory=False)
    d = d.rename(columns={"Unnamed: 0": "id_flux"})
    modele = joblib.load(PROJET / "interface" / "modele_final.joblib")
    d["proba_attaque"], d["prediction"], d["type_predit"] = scorer(modele, d)
    # niveau d'alerte : UDPFlood est difficile à séparer du trafic normal, donc « à confirmer »
    d["niveau"] = np.select([d["prediction"] == "Benign", d["type_predit"] == "UDPFlood"],
                            ["Normal", "Suspect (UDP à confirmer)"], default="Alerte")
    d["resultat"] = verdict(d["label_reel"].values, d["prediction"].values)   # VP / VN / FP / FN
    d["correct"] = np.where(d["prediction"] == d["label_reel"], "oui", "non")
    d = d.drop(columns=["label_predit"], errors="ignore")
    d[CAT] = d[CAT].fillna("missing")
    envoyer(es, "nidd-predictions", d)

    # ---- 2. comparaison des moteurs (semaine 3) -----------------------------------
    sk = pd.read_csv(PROJET / "resultats_sklearn.csv").assign(Moteur="scikit-learn")
    sp = pd.read_csv(PROJET / "resultats_spark.csv")
    r = pd.concat([sk, sp], ignore_index=True).rename(columns={
        "Modèle": "modele", "Moteur": "moteur", "Temps entraînement (s)": "temps_entrainement_s",
        "Temps prédiction (s)": "temps_prediction_s"})
    r.columns = [c.lower().replace("-", "_") for c in r.columns]
    envoyer(es, "nidd-resultats", r)

    # ---- 2b. passage à l'échelle (benchmark réalisé sur un autre PC) -----------------
    b = pd.read_csv(PROJET / "interface" / "donnees" / "benchmark_spark.csv", dtype={"taille": str})
    envoyer(es, "nidd-benchmark", b)

    # ---- 3. flux réels et synthétiques ------------------------------------------
    s = pd.read_csv(PROJET / "donnees_synthetiques" / "flux_synthetiques.csv",
                    dtype={c: str for c in CAT}, low_memory=False)
    communs = [c for c in s.columns]
    reel = (d.groupby("attack_type").sample(frac=1, random_state=1).groupby("attack_type").head(1500)
            [communs].copy())
    s["source"], reel["source"] = "synthétique (GAN)", "réel"
    both = pd.concat([reel, s], ignore_index=True)
    both[CAT] = both[CAT].fillna("missing")
    envoyer(es, "nidd-synthetique", both)

    # ---- 4. historique de l'interface (vide, alimenté par app.py) ----------------
    if es.indices.exists(index="nidd-interface"):
        es.indices.delete(index="nidd-interface")
    es.indices.create(index="nidd-interface",
                      settings={"number_of_shards": 1, "number_of_replicas": 0},
                      mappings={"properties": {"@timestamp": {"type": "date"},
                                               "modele": {"type": "keyword"},
                                               "type_predit": {"type": "keyword"},
                                               "niveau": {"type": "keyword"},
                                               "prediction": {"type": "keyword"},
                                               "proba_attaque": {"type": "float"},
                                               "source": {"type": "keyword"},
                                               "exemple_depart": {"type": "keyword"},
                                               "Proto": {"type": "keyword"},
                                               "State": {"type": "keyword"},
                                               "sTtl": {"type": "float"},
                                               "sMeanPktSz": {"type": "float"},
                                               "n_flux": {"type": "integer"},
                                               "n_malveillants": {"type": "integer"}}})
    print("nidd-interface     créé (vide)")


if __name__ == "__main__":
    main()
