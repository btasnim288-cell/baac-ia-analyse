"""
Modèle a priori (sans variables post-accident) + choix du seuil
Entrée : data/processed/baac_modele.csv
"""
import pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score

BASE_DIR = Path(__file__).resolve().parent.parent
df = pd.read_csv(BASE_DIR / "data" / "processed" / "baac_modele.csv",
                 sep=";", low_memory=False)

cat = ["place", "catu", "sexe", "trajet", "lum", "agg", "int", "atm", "catr", "circ",
       "vosp", "prof", "plan", "surf", "infra", "situ", "senc", "catv", "motor"]
num = ["age", "vma", "nbv", "heure", "jour_semaine", "weekend", "mois", "nuit", "metropole"]

X = df[cat + num].copy()
for c in cat:
    X[c] = X[c].astype(int).clip(lower=0)
y = df["grave"]
train, test = df["annee_fichier"] <= 2024, df["annee_fichier"] == 2025

modele = HistGradientBoostingClassifier(
    categorical_features=[c in cat for c in X.columns], class_weight="balanced",
    max_iter=300, learning_rate=0.08, early_stopping=True, random_state=42)
modele.fit(X[train], y[train])

y_te = y[test].values
p = modele.predict_proba(X[test])[:, 1]
print(f"AUC (2025)           : {roc_auc_score(y_te, p):.3f}")
print(f"Précision moyenne PR : {average_precision_score(y_te, p):.3f} "
      f"(hasard : {y_te.mean():.3f})")

print("\nSeuil | précision graves | rappel graves | usagers signalés")
for t in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
    pred = p >= t
    vp = int((pred & (y_te == 1)).sum())
    prec = vp / max(int(pred.sum()), 1)
    rappel = vp / int((y_te == 1).sum())
    print(f" {t:.1f}  |      {prec:.3f}       |     {rappel:.3f}     | {int(pred.sum()):,}")