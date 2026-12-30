"""Plateforme de détection d'intrusions 5G (dataset 5G-NIDD).

Lancement :  streamlit run app.py
Le modèle (modele_final.joblib) est un HistGradientBoosting à 9 classes, SANS la variable Offset.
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

# Résultats du modèle officiel sur le jeu de test (60 000 flux, semaine 1)
PERF = {"F1": 0.831, "Rappel": 0.938, "Précision": 0.746, "AUC": 0.873}  # VP 34161, FN 2265, FP 11647, VN 11927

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
    return 1 - pr[:, cl.index("Benign")], np.array(cl)[pr.argmax(axis=1)]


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


def verdict(p, type_pred):
    if p >= 0.5:
        st.error(f"ALERTE : flux malveillant (probabilité d'attaque {p:.1%}). Type le plus probable : {type_pred}")
    else:
        st.success(f"NORMAL : probabilité d'attaque {p:.1%}")
    st.progress(float(p))


NOTE_MODELE = ("Le modèle n'utilise pas la variable `Offset` (voir la page « Modèle et Offset »). "
               f"Sur 60 000 flux de test il détecte {PERF['Rappel']:.0%} des attaques, mais environ la moitié "
               "du trafic normal déclenche aussi une fausse alerte, et certaines attaques UDPFlood "
               "sont confondues avec du trafic normal.")

# ------------------------------------------------------------------ navigation
PAGES = ["Accueil", "Analyser un flux", "Analyser un fichier", "Surveillance", "Modèle et Offset"]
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
    c[1].metric("Attaques détectées", f"{PERF['Rappel']:.0%}")
    c[2].metric("Précision des alertes", f"{PERF['Précision']:.0%}")
    c[3].metric("Flux de test", "60 000")
    st.subheader("La chaîne complète")
    st.markdown(
        "1. **Données** : 5G-NIDD, 1,2 million de flux réseau (8 types d'attaques + trafic normal).\n"
        "2. **Apprentissage** : scikit-learn (semaine 1) puis Spark MLlib (semaine 3).\n"
        "3. **Données synthétiques** : un GAN (CTGAN) génère des flux artificiels pour tester la plateforme.\n"
        "4. **Détection** : cette interface (un flux ou un fichier) donne le verdict du modèle.\n"
        "5. **Stockage** : chaque prédiction faite ici est enregistrée dans **Elasticsearch**.\n"
        "6. **Supervision** : **Kibana** affiche le tableau de bord (et se met à jour tout seul).")
    st.subheader("Parcours conseillé")
    a, b, c3 = st.columns(3)
    a.markdown("**1. Analyser un flux**  \nChoisir une attaque, lancer la prédiction.")
    b.markdown("**2. Analyser un fichier**  \nCharger 180 flux synthétiques du GAN d'un coup.")
    c3.markdown("**3. Surveillance**  \nVoir les prédictions arriver dans Elasticsearch / Kibana.")
    st.warning(NOTE_MODELE)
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
                     "type_predit": t, "proba_attaque": p, "exemple_depart": str(base["attack_type"]),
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
            n_mal = int((p >= 0.5).sum())
            m = st.columns(3 if "label_reel" in res.columns else 2)
            m[0].metric("Flux analysés", f"{len(res):,}")
            m[1].metric("Alertes (flux malveillants)", f"{n_mal:,}")
            if "label_reel" in res.columns:
                bons = int((res["prediction"] == res["label_reel"]).sum())
                m[2].metric("Verdicts corrects", f"{bons / len(res):.1%}")
            st.bar_chart(res[res["prediction"] == "Malicious"]["type_predit"].value_counts())
            st.dataframe(res.head(1000))
            cle = f"{fichier.name}|{fichier.size}"
            if st.session_state.get("fichier_journalise") != cle:   # une seule fois par fichier
                st.session_state["fichier_journalise"] = cle
                journaliser({"source": "fichier", "n_flux": len(res), "n_malveillants": n_mal})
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
            agg = es_requete("/nidd-interface/_search", {"size": 0, "aggs": {"p": {"terms": {"field": "prediction"}}}})
            c = st.columns(3)
            c[0].metric("Prédictions faites ici", nb)
            c[1].metric("Alertes",
                        next((b["doc_count"] for b in agg["aggregations"]["p"]["buckets"] if b["key"] == "Malicious"), 0))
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

# ------------------------------------------------------------------ modèle et Offset
else:
    st.title("Modèle et Offset")
    st.subheader("Qu'est-ce que Offset, et pourquoi on l'a retiré ?")
    st.markdown(
        "`Offset` est **la position de l'enregistrement dans le fichier de capture** : un numéro de page, "
        "pas une propriété du trafic. Dans 5G-NIDD, chaque attaque a été capturée dans un fichier séparé, "
        "donc le numéro de page « trahit » le type d'attaque. Un modèle qui s'en sert triche : "
        "excellent sur ce dataset, inutilisable sur un vrai réseau.")
    st.table(pd.DataFrame({"Type": ["Normal (Benign)", "UDPFlood", "HTTPFlood", "Les 6 autres attaques"],
                           "Offset médian": ["≈ 19,7 millions", "≈ 10,2 millions", "≈ 8,3 millions", "< 3 millions"]}))
    st.subheader("Essayez vous-même")
    ex = charger_exemples()
    udp = ex[ex.attack_type == "UDPFlood"].iloc[0]
    avec = charger_modele("rf_binaire.joblib")
    offsets = np.linspace(0, 30e6, 61)
    lignes = pd.concat([udp[list(avec.feature_names_in_)].to_frame().T] * len(offsets), ignore_index=True)
    lignes["Offset"] = offsets
    p_avec, _ = predire(lignes, avec)
    p_off, _ = predire(pd.concat([udp[COLONNES].to_frame().T] * len(offsets), ignore_index=True))
    courbe = pd.DataFrame({"Offset": offsets, "Modèle avec Offset (ancien)": p_avec,
                           "Modèle sans Offset (officiel)": p_off}).set_index("Offset")
    st.write("Même flux **UDPFlood** (une vraie attaque), seul `Offset` change : probabilité d'attaque donnée par chaque modèle.")
    st.line_chart(courbe)
    st.markdown("L'ancien modèle passe de « attaque certaine » à « normal » juste en changeant ce numéro. "
                "Le modèle officiel n'a pas cette variable : sa réponse ne bouge pas.")
    st.subheader("Prix de l'honnêteté")
    st.table(pd.DataFrame({"": ["Avec Offset (triche)", "Sans Offset (officiel)"],
                           "F1": ["0,987", "0,831"], "AUC": ["0,996", "0,873"]}))
    st.subheader("Résultats des semaines précédentes")
    sk = pd.read_csv(DONNEES / "resultats_sklearn.csv").assign(Moteur="scikit-learn")
    sp = pd.read_csv(DONNEES / "resultats_spark.csv")
    r = pd.concat([sk, sp], ignore_index=True)[["Moteur", "Modèle", "Temps entraînement (s)", "Temps prédiction (s)"]]
    st.dataframe(r.round(2), hide_index=True)
    st.caption("Les scores F1 de ces semaines (0,97 à 0,99) ont été calculés avec Offset ; "
               "seuls les temps sont comparables entre moteurs.")
    st.subheader("Données synthétiques (GAN)")
    bilan = pd.read_csv(DONNEES / "bilan_gan.csv", index_col=0)
    st.dataframe(bilan, width="stretch")
    st.caption("Un classifieur distingue sans peine les flux synthétiques des vrais (AUC 1,0) : "
               "ils servent à tester la plateforme, pas à remplacer les données réelles.")
