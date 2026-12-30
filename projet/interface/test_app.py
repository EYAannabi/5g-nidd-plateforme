"""Tests de l'interface (AppTest). Lancer :  python test_app.py   (depuis le dossier interface)"""
import joblib, numpy as np, pandas as pd
from pathlib import Path
from streamlit.testing.v1 import AppTest

ICI = Path(__file__).parent
CAT = ["Proto", "State", "Cause", "sDSb", "dDSb"]
modele = joblib.load(ICI / "modele_final.joblib")
ex = pd.read_csv(ICI / "exemples.csv", dtype={c: str for c in CAT})


def attendu(df):
    X = df[list(modele.feature_names_in_)].copy()
    X[CAT] = X[CAT].fillna("missing").astype(str)
    return 1 - modele.predict_proba(X)[:, list(modele.classes_).index("Benign")]


def app():
    at = AppTest.from_file(str(ICI / "app.py"), default_timeout=60).run()
    assert not at.exception, at.exception
    return at


def aller(at, page):
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, (page, at.exception)
    return at


# 1. toutes les pages s'affichent
at = app()
for p in ["Accueil", "Analyser un flux", "Analyser un fichier", "Surveillance", "Modèle et résultats"]:
    aller(at, p)
print("5 pages OK")

# 2. formulaire : les 27 exemples donnent la même probabilité que le modèle direct
p_att = attendu(ex)
at = aller(app(), "Analyser un flux")
for i in range(len(ex)):
    at.selectbox[0].set_value(i).run()
    at.button[0].click().run()
    msg = (list(at.error) + list(at.warning) + list(at.success))[0].value
    p = float(msg.split("probabilité d'attaque ")[1].split("%")[0].replace(",", ".")) / 100
    assert abs(p - p_att[i]) < 0.0006, (i, p, p_att[i])
    assert msg.startswith(("ALERTE", "SUSPECT")) == (p_att[i] >= .5)
print("27/27 exemples identiques au modèle direct")
ok = ((p_att >= .5) == (ex.label_reel == "Malicious")).sum()
print(f"verdicts corrects : {ok}/{len(ex)}")

# 3. envoi d'un fichier : 45 flux réels
at = aller(app(), "Analyser un fichier")
at.file_uploader[0].set_value([("test_flux_45.csv", (ICI / "donnees" / "test_flux_45.csv").read_bytes(), "text/csv")]).run()
assert not at.exception, at.exception
print("fichier de 45 flux :", [m.value for m in at.metric])
