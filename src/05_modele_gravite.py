"""
Modèle de gravité : usager grave (tué ou hospitalisé) ou non
Entraînement : 2020-2024 | Test : 2025
Entrée : data/processed/baac_modele.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import (average_precision_score, classification_report,
                             confusion_matrix, roc_auc_score)

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "data" / "processed" / "baac_modele.csv"
OUT = BASE_DIR / "data" / "processed" / "importance_variables.csv"

df = pd.read_csv(SRC, sep=";", low_memory=False, dtype={"dep": str, "actp": str})
df["actp"] = df["actp"].astype("category").cat.codes      # code alphanumérique -> entier

# Variables exclues : identifiants, redondances, cible, coordonnées, département
exclues = ["num_acc", "an", "annee_fichier", "grave", "tranche_age", "periode",
           "dep", "lat", "long"]
cible = "grave"
X = df.drop(columns=[c for c in exclues if c in df.columns])
y = df[cible]

# Variables catégorielles (codes, pas des quantités)
categorielles = ["place", "catu", "sexe", "trajet", "secu1", "secu2", "locp", "actp",
                 "lum", "agg", "int", "atm", "col", "catr", "circ", "vosp", "prof",
                 "plan", "surf", "infra", "situ", "senc", "catv", "obs", "obsm",
                 "choc", "manv", "motor"]
masque_cat = [c in categorielles for c in X.columns]
for c in categorielles:
    if c in X:
        X[c] = X[c].astype(int).clip(lower=0)

# Découpage par année
train = df["annee_fichier"] <= 2024
test = df["annee_fichier"] == 2025
X_tr, y_tr, X_te, y_te = X[train], y[train], X[test], y[test]
print(f"Entraînement : {len(X_tr):,} lignes ({y_tr.mean():.1%} graves)")
print(f"Test (2025)  : {len(X_te):,} lignes ({y_te.mean():.1%} graves)")

# Modèle
modele = HistGradientBoostingClassifier(
    categorical_features=masque_cat, class_weight="balanced",
    max_iter=300, learning_rate=0.08, early_stopping=True,
    validation_fraction=0.1, random_state=42)
modele.fit(X_tr, y_tr)

# Évaluation
proba = modele.predict_proba(X_te)[:, 1]
pred = (proba >= 0.5).astype(int)
print(f"\nAUC (2025)           : {roc_auc_score(y_te, proba):.3f}")
print(f"Précision moyenne PR : {average_precision_score(y_te, proba):.3f} "
      f"(référence au hasard : {y_te.mean():.3f})")
print("\nMatrice de confusion (lignes = réel, colonnes = prédit) :")
print(confusion_matrix(y_te, pred))
print("\n", classification_report(y_te, pred, target_names=["non grave", "grave"], digits=3))

# Importance des variables (permutation sur un échantillon du test)
ech = X_te.sample(20000, random_state=42)
imp = permutation_importance(modele, ech, y_te.loc[ech.index], scoring="roc_auc",
                             n_repeats=3, random_state=42, n_jobs=-1)
res = (pd.DataFrame({"variable": X.columns, "importance": imp.importances_mean})
         .sort_values("importance", ascending=False))
res.to_csv(OUT, index=False, sep=";")
print("Variables les plus importantes :")
print(res.head(12).to_string(index=False))