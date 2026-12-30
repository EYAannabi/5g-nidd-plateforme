"""Entraîne le modèle déployé (HistGradientBoosting 9 classes, sans Offset) et l'enregistre dans
interface/modele_final.joblib.

Données : tout Combined.csv (dédoublonné) sauf les 60 000 flux du jeu de test de la semaine 1
(même échantillon et même découpage que le notebook). Choix du modèle sur une validation prélevée
dans l'entraînement ; le jeu de test n'est utilisé que pour l'évaluation finale.
Utilisation (depuis le dossier projet) :  python entrainer_modele_final.py  (≈ 2 minutes)
"""
import time, joblib, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, roc_auc_score, recall_score, precision_score

SEED = 42
cat = ['Proto', 'State', 'Cause', 'sDSb', 'dDSb']
df = pd.read_csv('../Combined.csv', index_col=0, dtype={'dDSb': 'object'}, low_memory=False).reset_index(drop=True)
df = df.drop_duplicates().reset_index(drop=True)
ym = df['Attack Type']
X = df.drop(columns=['Seq', 'Label', 'Attack Type', 'Attack Tool', 'sVid', 'dVid', 'Offset'])
yb = (df['Label'] == 'Malicious').astype(int)
X[cat] = X[cat].fillna('missing').astype(str)
del df
idx300, _ = train_test_split(X.index, train_size=300_000, stratify=ym, random_state=SEED)
itr, ite = train_test_split(idx300, test_size=0.2, stratify=ym.loc[idx300], random_state=SEED)
old = pd.read_csv('predictions_rf.csv', usecols=[0]).iloc[:, 0].values
assert np.array_equal(old, ite.values)
num = [c for c in X.columns if c not in cat]

def prep():
    return ColumnTransformer([('num', Pipeline([('i', SimpleImputer(strategy='constant', fill_value=-1)),
                                                ('s', StandardScaler())]), num),
                              ('cat', OneHotEncoder(handle_unknown='ignore'), cat)])


def prep():
    return ColumnTransformer([('num', Pipeline([('i', SimpleImputer(strategy='constant', fill_value=-1)),
                                                ('s', StandardScaler())]), num),
                              ('cat', OneHotEncoder(handle_unknown='ignore'), cat)])
tout = X.index.difference(ite)
tr_all, va = train_test_split(tout, test_size=0.05, stratify=ym.loc[tout], random_state=SEED)
print('train', len(tr_all), 'val', len(va), 'test', len(ite), flush=True)
def go(nom, clf, tr):
    p = Pipeline([('prep', prep()), ('clf', clf)])
    t0 = time.time(); p.fit(X.loc[tr], ym.loc[tr]); dt = time.time() - t0
    cl = list(p.classes_)
    out = []
    for idx in (va, ite):
        pr = p.predict_proba(X.loc[idx]); pa = 1 - pr[:, cl.index('Benign')]
        yt = yb.loc[idx]; h = pa >= .5
        out.append((f1_score(yt, h), roc_auc_score(yt, pa), precision_score(yt, h), recall_score(yt, h)))
    print(f'{nom:<40} val F1 {out[0][0]:.4f} | test F1 {out[1][0]:.4f} AUC {out[1][1]:.4f} P {out[1][2]:.3f} R {out[1][3]:.3f} ({dt:.0f}s)', flush=True)
    return p, out
HG = lambda **k: HistGradientBoostingClassifier(random_state=SEED, **k)
HG = lambda **k: HistGradientBoostingClassifier(random_state=SEED, **k)
modele, (val, test) = go('HistGradientBoosting 300 it., 63 feuilles', HG(max_iter=300, max_leaf_nodes=63, learning_rate=0.1), tr_all)
joblib.dump(modele, 'interface/modele_final.joblib', compress=3)
print('modèle enregistré : interface/modele_final.joblib')
