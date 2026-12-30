"""Entraîne le modèle officiel (HistGradientBoosting 9 classes, sans Offset) et l'enregistre
dans interface/modele_final.joblib. Même échantillon et même découpage que la semaine 1.
Utilisation (depuis le dossier projet) :  python entrainer_modele_final.py   (Combined.csv attendu dans le dossier parent)
"""
import time, joblib, numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier, ExtraTreesClassifier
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

# Choix du modèle : comparé à 4 autres sur une validation prise dans l'entraînement (voir README),
# puis évalué une seule fois sur le jeu de test.
p = Pipeline([('prep', prep()),
              ('clf', HistGradientBoostingClassifier(max_iter=150, learning_rate=0.1, class_weight='balanced', random_state=SEED))])
t0 = time.time(); p.fit(X.loc[itr], ym.loc[itr]); print(f'entraînement : {time.time() - t0:.0f} s')
pr = p.predict_proba(X.loc[ite]); cl = list(p.classes_)
proba = 1 - pr[:, cl.index('Benign')]; h = (proba >= .5).astype(int); yt = yb.loc[ite]
print(f'F1 {f1_score(yt, h):.4f}  AUC {roc_auc_score(yt, proba):.4f}  précision {precision_score(yt, h):.3f}  rappel {recall_score(yt, h):.3f}')
joblib.dump(p, 'interface/modele_final.joblib', compress=3)
