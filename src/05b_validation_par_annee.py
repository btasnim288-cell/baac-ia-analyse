"""
Validation année par année : chaque année sert de test, le modèle est entraîné sur les 5 autres.
Entrée : data/processed/baac_modele.csv
Sortie : data/processed/validation_par_annee.csv
"""
import pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, recall_score, precision_score

BASE_DIR = Path(__file__).resolve().parent.parent
df = pd.read_csv(BASE_DIR / "data" / "processed" / "baac_modele.csv",
                 sep=";", low_memory=False, dtype={"dep": str, "actp": str})
df["actp"] = df["actp"].astype("category").cat.codes

exclues = ["num_acc", "an", "annee_fichier", "grave", "tranche_age", "periode",
           "dep", "lat", "long"]
categorielles = ["place", "catu", "sexe", "trajet", "secu1", "secu2", "locp", "actp",
                 "lum", "agg", "int", "atm", "col", "catr", "circ", "vosp", "prof",
                 "plan", "surf", "infra", "situ", "senc", "catv", "obs", "obsm",
                 "choc", "manv", "motor"]

X = df.drop(columns=[c for c in exclues if c in df.columns])
for c in categorielles:
    if c in X:
        X[c] = X[c].astype(int).clip(lower=0)
masque_cat = [c in categorielles for c in X.columns]
y = df["grave"]

lignes = []
for annee in sorted(df["annee_fichier"].unique()):
    test = df["annee_fichier"] == annee
    m = HistGradientBoostingClassifier(
        categorical_features=masque_cat, class_weight="balanced", max_iter=300,
        learning_rate=0.08, early_stopping=True, validation_fraction=0.1, random_state=42)
    m.fit(X[~test], y[~test])
    p = m.predict_proba(X[test])[:, 1]
    pred = p >= 0.5
    lignes.append({"annee_test": int(annee), "usagers": int(test.sum()),
                   "part_graves": round(y[test].mean(), 3),
                   "AUC": round(roc_auc_score(y[test], p), 3),
                   "precision_moyenne": round(average_precision_score(y[test], p), 3),
                   "precision_graves": round(precision_score(y[test], pred), 3),
                   "rappel_graves": round(recall_score(y[test], pred), 3)})
    print(lignes[-1])

res = pd.DataFrame(lignes)
res.to_csv(BASE_DIR / "data" / "processed" / "validation_par_annee.csv", sep=";", index=False)
print("\n", res.to_string(index=False))
print(f"\nAUC moyenne : {res['AUC'].mean():.3f} | écart entre années : "
      f"{res['AUC'].min():.3f} à {res['AUC'].max():.3f}")