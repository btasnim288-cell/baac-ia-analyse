"""
Figures du rapport : courbes ROC/PR, importance des variables, gravité par heure/vitesse/âge
Sorties : docs/figures/*.png
"""
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_curve, precision_recall_curve, roc_auc_score, average_precision_score

BASE_DIR = Path(__file__).resolve().parent.parent
FIG = BASE_DIR / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(BASE_DIR / "data" / "processed" / "baac_modele.csv",
                 sep=";", low_memory=False, dtype={"dep": str, "actp": str})
df["actp"] = df["actp"].astype("category").cat.codes
y = df["grave"]
train, test = df["annee_fichier"] <= 2024, df["annee_fichier"] == 2025

CAT_COMPLET = ["place", "catu", "sexe", "trajet", "secu1", "secu2", "locp", "actp", "lum", "agg",
               "int", "atm", "col", "catr", "circ", "vosp", "prof", "plan", "surf", "infra",
               "situ", "senc", "catv", "obs", "obsm", "choc", "manv", "motor"]
EXCLUES = ["num_acc", "an", "annee_fichier", "grave", "tranche_age", "periode", "dep", "lat", "long"]
CAT_PRIORI = ["place", "catu", "sexe", "trajet", "lum", "agg", "int", "atm", "catr", "circ",
              "vosp", "prof", "plan", "surf", "infra", "situ", "senc", "catv", "motor"]
NUM_PRIORI = ["age", "vma", "nbv", "heure", "jour_semaine", "weekend", "mois", "nuit", "metropole"]


def entrainer(colonnes, cat):
    X = df[colonnes].copy()
    for c in cat:
        if c in X:
            X[c] = X[c].astype(int).clip(lower=0)
    m = HistGradientBoostingClassifier(
        categorical_features=[c in cat for c in X.columns], class_weight="balanced",
        max_iter=300, learning_rate=0.08, early_stopping=True, random_state=42)
    m.fit(X[train], y[train])
    return m.predict_proba(X[test])[:, 1]


print("Entraînement du modèle complet...")
p_complet = entrainer([c for c in df.columns if c not in EXCLUES], CAT_COMPLET)
print("Entraînement du modèle a priori...")
p_priori = entrainer(CAT_PRIORI + NUM_PRIORI, CAT_PRIORI)
y_te = y[test].values

# --- Figure 1 : ROC et précision-rappel ---
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
for nom, p in (("Modèle complet", p_complet), ("Modèle a priori", p_priori)):
    fpr, tpr, _ = roc_curve(y_te, p)
    ax[0].plot(fpr, tpr, label=f"{nom} (AUC = {roc_auc_score(y_te, p):.3f})")
    pr, rc, _ = precision_recall_curve(y_te, p)
    ax[1].plot(rc, pr, label=f"{nom} (AP = {average_precision_score(y_te, p):.3f})")
ax[0].plot([0, 1], [0, 1], "k--", label="Hasard")
ax[0].set(title="Courbe ROC (test 2025)", xlabel="Taux de faux positifs", ylabel="Taux de vrais positifs")
ax[1].axhline(y_te.mean(), color="k", linestyle="--", label=f"Hasard ({y_te.mean():.3f})")
ax[1].set(title="Précision-rappel (test 2025)", xlabel="Rappel", ylabel="Précision")
ax[0].legend(); ax[1].legend()
plt.tight_layout(); plt.savefig(FIG / "07_roc_pr.png", dpi=200); plt.close()

# --- Figure 2 : importance des variables (fichier produit par 05_modele_gravite.py) ---
imp = pd.read_csv(BASE_DIR / "data" / "processed" / "importance_variables.csv", sep=";").head(12)
plt.figure(figsize=(8, 5))
plt.barh(imp["variable"][::-1], imp["importance"][::-1])
plt.title("Importance des variables (baisse d'AUC par permutation)")
plt.xlabel("Importance"); plt.tight_layout()
plt.savefig(FIG / "07_importance.png", dpi=200); plt.close()

# --- Figure 3 : part d'usagers graves selon l'heure, la vitesse autorisée et l'âge ---
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
df.groupby("heure")["grave"].mean().plot(ax=ax[0], marker="o")
ax[0].set(title="Part de graves selon l'heure", xlabel="Heure", ylabel="Part de graves")
vma = df[df["vma"].isin([30, 50, 70, 80, 90, 110, 130])].groupby("vma")["grave"].mean()
vma.plot.bar(ax=ax[1])
ax[1].set(title="Selon la vitesse maximale autorisée", xlabel="VMA (km/h)")
df.groupby("tranche_age", observed=True)["grave"].mean().plot.bar(ax=ax[2])
ax[2].set(title="Selon la tranche d'âge", xlabel="Tranche d'âge")
plt.tight_layout(); plt.savefig(FIG / "07_gravite_selon.png", dpi=200); plt.close()

print("✅ Figures enregistrées dans", FIG)