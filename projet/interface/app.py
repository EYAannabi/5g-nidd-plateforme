"""Plateforme de détection d'intrusions 5G (dataset 5G-NIDD).

Lancement :  streamlit run app.py
Le modèle (modele_final.joblib) est un HistGradientBoosting (scikit-learn) à 9 classes, sans la variable Offset.
Elasticsearch / Kibana sont facultatifs : sans eux, la détection fonctionne quand même.
"""
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ICI = Path(__file__).parent
DONNEES = ICI / "donnees"
CAT_COLS = ["Proto", "State", "Cause", "sDSb", "dDSb"]
ES_URL = os.environ.get("ES_URL", "http://127.0.0.1:9200")
KIBANA_URL = os.environ.get("KIBANA_URL", "http://localhost:5601")
DASHBOARD_URL = f"{KIBANA_URL}/app/dashboards#/view/nidd-dashboard"

PRINCIPAUX = ["Proto", "State", "Cause", "sTtl", "sMeanPktSz", "sHops", "SrcGap",
              "DstGap", "SrcBytes", "SrcLoad", "TotBytes", "TcpRtt", "SynAck", "DstTCPBase", "SrcWin"]

AIDE = {
    "Proto": "Protocole du flux",
    "State": "État de la connexion",
    "Cause": "Cause de l'enregistrement du flux",
    "sTtl": "TTL des paquets envoyés par la source",
    "sMeanPktSz": "Taille moyenne des paquets de la source (octets)",
    "sHops": "Nombre de sauts depuis la source",
    "SrcGap": "Octets manquants côté source (TCP)",
    "DstGap": "Octets manquants côté destination (TCP)",
    "SrcBytes": "Octets envoyés par la source",
    "SrcLoad": "Débit de la source (bits/s)",
    "TotBytes": "Octets échangés au total",
    "TcpRtt": "Temps aller-retour TCP (s)",
    "SynAck": "Délai entre SYN et SYN-ACK (s)",
    "DstTCPBase": "Numéro de séquence TCP initial de la destination",
    "SrcWin": "Fenêtre TCP annoncée par la source",
}

# Résultats du modèle sur le jeu de test (60 000 flux) : VP 36 410, FN 16, FP 13 780, VN 9 794
PERF = {"F1": 0.841, "Rappel": 0.9996, "Fiabilité": 0.9999, "AUC": 0.872}

st.set_page_config(page_title="Plateforme de détection d'intrusions 5G", layout="wide")


# ------------------------------------------------------------------ modèle
@st.cache_resource
def charger_modele(fichier="modele_final.joblib"):
    return joblib.load(ICI / fichier)


@st.cache_data
def charger_exemples():
    return pd.read_csv(ICI / "exemples.csv", dtype={c: str for c in CAT_COLS})


modele = charger_modele()
COLONNES = list(modele.feature_names_in_)
CLASSES = list(modele.classes_)
encodeur = modele.named_steps["prep"].named_transformers_["cat"]
CATEGORIES = {c: [str(v) for v in vals] for c, vals in zip(CAT_COLS, encodeur.categories_)}


def predire(df, m=None):
    """Même formatage qu'à l'entraînement. Retourne (proba d'attaque, type le plus probable)."""
    m = m or modele
    cols = list(m.feature_names_in_)
    X = df[cols].copy()
    X[CAT_COLS] = X[CAT_COLS].fillna("missing").astype(str)
    num = [c for c in cols if c not in CAT_COLS]
    X[num] = X[num].apply(pd.to_numeric, errors="coerce")   # vide -> NaN -> -1 dans le pipeline
    pr = m.predict_proba(X)
    cl = list(m.classes_)
    if len(cl) == 2:                                        # modèle binaire (page Offset)
        return pr[:, 1], np.where(pr[:, 1] >= 0.5, "Malicious", "Benign")
    i0 = cl.index("Benign")
    att = np.delete(pr, i0, axis=1)                         # type d'attaque le plus probable (hors Benign)
    return 1 - pr[:, i0], np.delete(np.array(cl), i0)[att.argmax(axis=1)]


# ------------------------------------------------------------------ Elasticsearch / Kibana
def journaliser(doc):
    """Envoie une ligne d'historique à Elasticsearch (index nidd-interface). Facultatif."""
    try:
        doc = {"@timestamp": datetime.now(timezone.utc).isoformat(), "modele": "HistGB sans Offset", **doc}
        req = urllib.request.Request(f"{ES_URL}/nidd-interface/_doc", json.dumps(doc).encode(),
                                     {"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=2).read()
    except Exception:
        pass


@st.cache_data(ttl=10)
def etat_services():
    def ok(url):
        try:
            urllib.request.urlopen(url, timeout=1.5).read()
            return True
        except Exception:
            return False
    return ok(ES_URL), ok(f"{KIBANA_URL}/api/status")


def es_requete(chemin, corps=None):
    req = urllib.request.Request(f"{ES_URL}{chemin}", json.dumps(corps).encode() if corps else None,
                                 {"Content-Type": "application/json"},
                                 method="POST" if corps else "GET")
    return json.loads(urllib.request.urlopen(req, timeout=3).read())


def champ(colonne, valeur, cle):
    if colonne in CATEGORIES:
        options = CATEGORIES[colonne]
        if valeur not in options:
            options = options + [valeur]
        return st.selectbox(colonne, options, index=options.index(valeur), key=cle, help=AIDE.get(colonne))
    return st.number_input(colonne, value=None if pd.isna(valeur) else float(valeur), format="%.6f",
                           key=cle, help=AIDE.get(colonne), placeholder="vide = non mesuré")


def niveau(p, type_pred):
    if p < 0.5:
        return "Normal"
    return "Suspect (UDP à confirmer)" if type_pred == "UDPFlood" else "Alerte"


def verdict(p, type_pred):
    n = niveau(p, type_pred)
    if n == "Alerte":
        st.error(f"ALERTE : flux malveillant, type {type_pred} (probabilité d'attaque {p:.1%})")
    elif n.startswith("Suspect"):
        st.warning(f"SUSPECT : trafic de type UDP à confirmer (probabilité d'attaque {p:.1%}). "
                   "Les flux UDP malveillants et normaux se ressemblent : une vérification est conseillée.")
    else:
        st.success(f"NORMAL : probabilité d'attaque {p:.1%}")
    st.progress(float(p))


NOTE_MODELE = ("Niveaux : **Alerte** = attaque identifiée (type précisé) ; **Suspect** = trafic UDP à confirmer, "
               "car certaines attaques UDPFlood et le trafic normal ont des caractéristiques proches ; **Normal**.")

# ------------------------------------------------------------------ navigation
PAGES = ["Accueil", "Analyser un flux", "Analyser un fichier", "Surveillance", "Modèle et résultats"]
with st.sidebar:
    st.title("Détection d'intrusions 5G")
    page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    es_ok, kb_ok = etat_services()
    st.divider()
    st.caption("Services")
    st.write(f"{'🟢' if es_ok else '🔴'} Elasticsearch  \n{'🟢' if kb_ok else '🔴'} Kibana")
    st.caption("Modèle : HistGradientBoosting, sans Offset")

# ------------------------------------------------------------------ Accueil
if page == "Accueil":
    st.title("Plateforme de détection d'intrusions dans un réseau 5G")
    st.write("Projet Big Data (3TEL) sur le dataset **5G-NIDD** : une même chaîne de bout en bout, "
             "des données brutes jusqu'à la supervision.")
    c = st.columns(4)
    c[0].metric("F1 (jeu de test)", f"{PERF['F1']:.2f}")
    c[1].metric("Attaques détectées", f"{PERF['Rappel']:.2%}")
    c[2].metric("Fiabilité des alertes", f"{PERF['Fiabilité']:.2%}")
    c[3].metric("Flux de test", "60 000")
    st.subheader("La chaîne complète")
    st.markdown(
        "1. **Données** : 5G-NIDD, 1,2 million de flux réseau (8 types d'attaques + trafic normal).\n"
        "2. **Apprentissage** : scikit-learn (modèle déployé) ; Spark MLlib pour l'étude du passage à l'échelle.\n"
        "3. **Données synthétiques** : un GAN (CTGAN) génère des flux artificiels pour tester la plateforme.\n"
        "4. **Détection** : cette interface (un flux ou un fichier) donne le verdict du modèle.\n"
        "5. **Stockage** : chaque prédiction faite ici est enregistrée dans **Elasticsearch**.\n"
        "6. **Supervision** : **Kibana** affiche le tableau de bord (et se met à jour tout seul).")
    st.subheader("Parcours conseillé")
    a, b, c3 = st.columns(3)
    a.markdown("**1. Analyser un flux**  \nChoisir une attaque, lancer la prédiction.")
    b.markdown("**2. Analyser un fichier**  \nCharger 180 flux synthétiques du GAN d'un coup.")
    c3.markdown("**3. Surveillance**  \nVoir les prédictions arriver dans Elasticsearch / Kibana.")
    st.info(NOTE_MODELE)
    if not es_ok:
        st.info("Elasticsearch est arrêté : la détection fonctionne, mais l'historique et la "
                "surveillance sont indisponibles (lancer `elastic/demarrer_elastic.ps1`).")

# ------------------------------------------------------------------ un flux
elif page == "Analyser un flux":
    st.title("Analyser un flux réseau")
    exemples = charger_exemples()
    noms = [f"{r.attack_type} n°{i + 1}" for i, r in
            zip(exemples.groupby("attack_type").cumcount(), exemples.itertuples())]
    choix = st.selectbox("Partir d'un exemple réel (jeu de test), puis modifier les valeurs",
                         range(len(noms)), format_func=lambda i: noms[i])
    base = exemples.iloc[choix]

    with st.form("flux"):
        saisie = {}
        st.subheader("Attributs principaux")
        cols = st.columns(3)
        for i, c in enumerate(PRINCIPAUX):
            with cols[i % 3]:
                saisie[c] = champ(c, base[c], f"{c}_{choix}")
        with st.expander("Autres attributs (avancé)"):
            cols = st.columns(3)
            for i, c in enumerate([c for c in COLONNES if c not in PRINCIPAUX]):
                with cols[i % 3]:
                    saisie[c] = champ(c, base[c], f"{c}_{choix}")
        envoye = st.form_submit_button("Prédire", type="primary")

    if envoye:
        ligne = pd.DataFrame([saisie]).replace({None: np.nan})
        p, t = predire(ligne)
        p, t = float(p[0]), str(t[0])
        verdict(p, t)
        journaliser({"source": "formulaire", "prediction": "Malicious" if p >= 0.5 else "Benign",
                     "niveau": niveau(p, t), "type_predit": t, "proba_attaque": p, "exemple_depart": str(base["attack_type"]),
                     "Proto": str(saisie["Proto"]), "State": str(saisie["State"]),
                     "sTtl": saisie["sTtl"], "sMeanPktSz": saisie["sMeanPktSz"]})
        st.info(f"Étiquette réelle de l'exemple de départ : {base['label_reel']} ({base['attack_type']}). "
                "Elle ne vaut plus si vous avez modifié des valeurs.")
        st.caption(NOTE_MODELE)

# ------------------------------------------------------------------ un fichier
elif page == "Analyser un fichier":
    st.title("Analyser un fichier CSV")
    st.write(f"Le fichier doit contenir les {len(COLONNES)} colonnes du dataset (même format que `Combined.csv`, "
             "sans `Offset`). Les colonnes `label_reel` et `attack_type`, si elles existent, servent à vérifier le résultat.")
    a, b = st.columns(2)
    a.download_button("Télécharger un fichier d'exemple (180 flux synthétiques)",
                      (DONNEES / "flux_synthetiques_exemple.csv").read_bytes(),
                      "flux_synthetiques_exemple.csv", "text/csv")
    b.download_button("Télécharger un fichier d'exemple (45 flux réels)",
                      (DONNEES / "test_flux_45.csv").read_bytes(), "test_flux_45.csv", "text/csv")
    fichier = st.file_uploader("Fichier CSV", type="csv")
    if fichier is not None:
        data = pd.read_csv(fichier, dtype={c: str for c in CAT_COLS}, low_memory=False)
        manquantes = [c for c in COLONNES if c not in data.columns]
        if manquantes:
            st.error("Colonnes manquantes : " + ", ".join(manquantes))
        elif data.empty:
            st.warning("Le fichier ne contient aucune ligne.")
        else:
            p, t = predire(data)
            res = data.copy()
            res.insert(0, "prediction", np.where(p >= 0.5, "Malicious", "Benign"))
            res.insert(1, "proba_attaque", p.round(4))
            res.insert(2, "type_predit", t)
            res.insert(3, "niveau", [niveau(a, b) for a, b in zip(p, t)])
            n_mal = int((p >= 0.5).sum())
            m = st.columns(4 if "label_reel" in res.columns else 3)
            m[0].metric("Flux analysés", f"{len(res):,}")
            m[1].metric("Alertes", f"{int((res['niveau'] == 'Alerte').sum()):,}")
            m[2].metric("Suspects (UDP à confirmer)", f"{int(res['niveau'].str.startswith('Suspect').sum()):,}")
            if "label_reel" in res.columns:
                bons = int((res["prediction"] == res["label_reel"]).sum())
                m[3].metric("Verdicts corrects", f"{bons / len(res):.1%}")
            st.bar_chart(res[res["prediction"] == "Malicious"]["type_predit"].value_counts())
            st.dataframe(res.head(1000))
            cle = f"{fichier.name}|{fichier.size}"
            if st.session_state.get("fichier_journalise") != cle:   # une seule fois par fichier
                st.session_state["fichier_journalise"] = cle
                journaliser({"source": "fichier", "n_flux": len(res), "n_malveillants": n_mal,
                             "niveau": "Fichier"})
            st.download_button("Télécharger les résultats", res.to_csv(index=False),
                               "resultats_prediction.csv", "text/csv")
            st.caption(NOTE_MODELE)

# ------------------------------------------------------------------ surveillance
elif page == "Surveillance":
    st.title("Surveillance")
    if not es_ok:
        st.error("Elasticsearch ne répond pas. Lancer `elastic/demarrer_elastic.ps1` "
                 "(environ 9 minutes au premier démarrage de la session), puis `python elastic/indexer.py`.")
    else:
        try:
            nb = es_requete("/nidd-interface/_count")["count"]
            tot = es_requete("/nidd-predictions/_count")["count"]
            r = es_requete("/nidd-interface/_search", {"size": 15, "sort": [{"@timestamp": "desc"}]})
            agg = es_requete("/nidd-interface/_search", {"size": 0, "aggs": {
                "p": {"terms": {"field": "prediction"}}, "f": {"sum": {"field": "n_malveillants"}}}})
            c = st.columns(3)
            c[0].metric("Prédictions faites ici", nb)
            seuls = next((b["doc_count"] for b in agg["aggregations"]["p"]["buckets"] if b["key"] == "Malicious"), 0)
            c[1].metric("Flux malveillants détectés", int(seuls + agg["aggregations"]["f"]["value"]))
            c[2].metric("Flux de test indexés", f"{tot:,}")
            st.subheader("Dernières prédictions (lues dans Elasticsearch)")
            lignes = [h["_source"] for h in r["hits"]["hits"]]
            if lignes:
                st.dataframe(pd.DataFrame(lignes).drop(columns=["modele"], errors="ignore"),
                             width="stretch")
            else:
                st.info("Aucune prédiction pour l'instant : faites-en une dans « Analyser un flux ».")
            st.button("Actualiser")
        except Exception as e:
            st.warning(f"Les index n'existent pas encore : lancer `python elastic/indexer.py` ({e})")
    st.link_button("Ouvrir le tableau de bord Kibana", DASHBOARD_URL, type="primary")
    if kb_ok:
        st.caption("Aperçu intégré (se rafraîchit toutes les 10 secondes) :")
        st.iframe(f"{DASHBOARD_URL}?embed=true&_g=(refreshInterval:(pause:!f,value:10000),time:(from:now-5y,to:now))",
                  height=700)

# ------------------------------------------------------------------ modèle et résultats
else:
    st.title("Modèle et résultats")
    st.subheader("Le modèle déployé")
    st.markdown(
        "- **Algorithme** : HistGradientBoosting (scikit-learn), 9 classes (trafic normal + 8 types d'attaques).\n"
        "- **Entraînement** : 1,1 million de flux ; **évaluation** : 60 000 flux jamais vus.\n"
        "- **Résultats** : F1 0,84 ; 99,96 % des attaques détectées ; les alertes de niveau « Alerte » "
        "sont justifiées dans 99,99 % des cas.\n"
        "- **Niveau « Suspect »** : les attaques UDPFlood et une partie du trafic normal sont proches ; "
        "ces flux sont signalés « à confirmer ».")
    st.subheader("Sélection des variables : le cas de Offset")
    st.markdown(
        "`Offset` est la **position de l'enregistrement dans le fichier de capture** (comparable à un numéro de page). "
        "Dans 5G-NIDD chaque attaque a été capturée dans un fichier distinct : cette variable est donc liée au "
        "protocole de collecte et non au trafic. Elle améliore les scores sur ce dataset (F1 0,987 dans les premiers "
        "notebooks) mais ne se généralise pas à un autre réseau ; elle est donc exclue du modèle déployé, "
        "afin que la décision repose uniquement sur les caractéristiques du trafic.")
    st.table(pd.DataFrame({"Type": ["Normal (Benign)", "UDPFlood", "HTTPFlood", "Les 6 autres attaques"],
                           "Offset médian": ["≈ 19,7 millions", "≈ 10,2 millions", "≈ 8,3 millions", "< 3 millions"]}))
    ex = charger_exemples()
    udp = ex[ex.attack_type == "UDPFlood"].iloc[0]
    avec = charger_modele("rf_binaire.joblib")
    offsets = np.linspace(0, 30e6, 61)
    lignes = pd.concat([udp[list(avec.feature_names_in_)].to_frame().T] * len(offsets), ignore_index=True)
    lignes["Offset"] = offsets
    p_avec, _ = predire(lignes, avec)
    p_off, _ = predire(pd.concat([udp[COLONNES].to_frame().T] * len(offsets), ignore_index=True))
    courbe = pd.DataFrame({"Avec Offset (premiers notebooks)": p_avec,
                           "Sans Offset (modèle déployé)": p_off}, index=pd.Index(offsets, name="Offset"))
    st.write("Même flux UDPFlood ; seule la valeur de `Offset` change. Probabilité d'attaque selon le modèle :")
    st.line_chart(courbe)
    st.caption("Le modèle déployé ne dépend pas de cette valeur : sa réponse reste constante.")

    st.subheader("Passage à l'échelle : scikit-learn et Spark")
    bm = pd.read_csv(DONNEES / "benchmark_spark.csv", dtype={"taille": str})
    st.markdown("Mesures réalisées sur un autre PC (WSL2, 24 Go de RAM, 10 cœurs), Random Forest de 50 arbres, "
                "jeu d'entraînement dupliqué de 1 à 40 fois ; Spark en mode `local[*]`.")
    a, b = st.columns(2)
    a.write("Temps d'entraînement (s)")
    a.bar_chart(bm.pivot(index="taille", columns="moteur", values="temps_entrainement_s"))
    b.write("Mémoire maximale (Go)")
    b.bar_chart(bm.pivot(index="taille", columns="moteur", values="ram_max_go"))
    st.markdown("scikit-learn est plus rapide à 1 million de lignes ; **Spark devient plus rapide dès ≈ 5 millions** "
                "et reste utilisable à 39 millions de lignes, où scikit-learn est arrêté par manque de mémoire. "
                "Le F1 est comparable (0,98 à 0,99) : Spark n'améliore pas le modèle, il permet de traiter des données plus grandes.")
    sk = pd.read_csv(DONNEES / "resultats_sklearn.csv").assign(Moteur="scikit-learn")
    sp = pd.read_csv(DONNEES / "resultats_spark.csv")
    r = pd.concat([sk, sp], ignore_index=True)[["Moteur", "Modèle", "F1", "Temps entraînement (s)"]]
    st.write("Comparaison initiale sur 300 000 flux (semaine 3) :")
    st.dataframe(r.round(3), hide_index=True)

    st.subheader("Données synthétiques (GAN)")
    bilan = pd.read_csv(DONNEES / "bilan_gan.csv", index_col=0)
    st.dataframe(bilan, width="stretch")
    st.caption("Les flux générés servent à tester la plateforme ; un classifieur les distingue des vrais flux (AUC 1,0), "
               "ils ne remplacent donc pas des données réelles.")
