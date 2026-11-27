"""
Projet BAAC 2025 - Détection des Valeurs Aberrantes : Z-Score vs IQR (Boxplot)
Auteurs : Tasnim & Binôme
Objectif : Démontrer les limites du Z-Score sur données asymétriques et la supériorité de la méthode IQR.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_USAGERS = BASE_DIR / "data" / "processed" / "2025" / "nettoye" / "usagers_2025.csv"
DOSSIER_FIG = BASE_DIR / "docs" / "figures"
DOSSIER_FIG.mkdir(parents=True, exist_ok=True)

print("=" * 75)
print("COMPARAISON DE LA DETECTION DES OUTLIERS : Z-SCORE vs IQR (BOXPLOT)")
print("=" * 75)

# 1. Chargement des données
df = pd.read_csv(FICHIER_USAGERS, sep=";", encoding="utf-8-sig", low_memory=False)
df["an_nais_num"] = pd.to_numeric(df["an_nais"], errors="coerce")
df["age"] = 2025 - df["an_nais_num"]
ages = df["age"].dropna()

# =============================================================================
# METHODE 1 : LE Z-SCORE (Approche Paramétrique - Sensible)
# =============================================================================
mu = ages.mean()
sigma = ages.std()
z_scores = (ages - mu) / sigma

# Seuil standard : |Z| > 3
outliers_zscore = ages[np.abs(z_scores) > 3]

print("\n--- 1. METHODE DU Z-SCORE (Seuil |Z| > 3) ---")
print(f"Moyenne (µ)    : {mu:.2f} ans")
print(f"Écart-type (σ) : {sigma:.2f} ans")
print(f"Outliers détectés par Z-Score : {len(outliers_zscore):,} individus")
print(f"Borne Z-Score max théorique   : {mu + 3 * sigma:.1f} ans")

# =============================================================================
# METHODE 2 : L'IQR DE TUKEY / BOXPLOT (Solution Optimale Robuste)
# =============================================================================
q1 = ages.quantile(0.25)
q3 = ages.quantile(0.75)
iqr = q3 - q1

borne_inf = q1 - 1.5 * iqr
borne_sup = q3 + 1.5 * iqr

outliers_iqr = ages[(ages < borne_inf) | (ages > borne_sup)]

print("\n--- 2. METHODE DE L'IQR / BOXPLOT (Solution Optimale) ---")
print(f"Q1 (25%) : {q1:.1f} ans | Médiane (50%) : {ages.median():.1f} ans | Q3 (75%) : {q3:.1f} ans")
print(f"Écart Interquartile (IQR) : {iqr:.1f} ans")
print(f"Intervalle valide IQR     : [{borne_inf:.1f} ans ; {borne_sup:.1f} ans]")
print(f"Outliers détectés par IQR : {len(outliers_iqr):,} individus")

# =============================================================================
# 3. VISUALISATION COMPARATIVE
# =============================================================================
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Graphique A : Z-score sur la distribution
sns.histplot(ages, bins=40, ax=axes[0], color="#3498db", kde=True)
axes[0].axvline(mu + 3*sigma, color="#e74c3c", linestyle="--", linewidth=2, label=f"Seuil Z=+3 ({mu + 3*sigma:.1f} ans)")
axes[0].set_title("Méthode Z-Score (Sensible à la non-normalité)", fontweight="bold")
axes[0].set_xlabel("Âge")
axes[0].set_ylabel("Effectif")
axes[0].legend()

# Graphique B : Boxplot IQR de Tukey
sns.boxplot(x=ages, ax=axes[1], color="#2ecc71", flierprops={"markerfacecolor": "#e74c3c", "markersize": 3})
axes[1].axvline(borne_sup, color="#c0392b", linestyle=":", linewidth=2, label=f"Borne IQR sup ({borne_sup:.1f} ans)")
axes[1].set_title("Méthode IQR / Boxplot (Solution Optimale Robuste)", fontweight="bold")
axes[1].set_xlabel("Âge")
axes[1].legend()

plt.tight_layout()
fichier_out = DOSSIER_FIG / "06_outliers_zscore_vs_iqr.png"
plt.savefig(fichier_out, dpi=300)
plt.close()

print(f"\n✓ Graphique comparatif enregistré dans : {fichier_out}")
print("=" * 75)