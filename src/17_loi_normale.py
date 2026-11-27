"""
Projet BAAC 2025 - Analyse de la Loi Normale
Auteurs : Tasnim & Binôme
Objectif : Ajustement d'une loi normale sur l'âge des usagers, test d'asymétrie et visualisation.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm, skew, kurtosis

# 1. Chemins
BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_USAGERS = BASE_DIR / "data" / "processed" / "2025" / "nettoye" / "usagers_2025.csv"
DOSSIER_FIG = BASE_DIR / "docs" / "figures"
DOSSIER_FIG.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("TEST D'AJUSTEMENT DE LA LOI NORMALE SUR L'ÂGE DES USAGERS")
print("=" * 70)

# 2. Chargement des données propres
df = pd.read_csv(FICHIER_USAGERS, sep=";", encoding="utf-8-sig", low_memory=False)

# Calcul et filtrage des âges valides
df["an_nais_num"] = pd.to_numeric(df["an_nais"], errors="coerce")
df["age"] = 2025 - df["an_nais_num"]
ages = df["age"].dropna()
ages = ages[(ages >= 0) & (ages <= 105)]

# 3. Paramètres statistiques
mu = ages.mean()
sigma = ages.std()
mediane = ages.median()
asymetrie = skew(ages)
aplatissement = kurtosis(ages)

print(f"Effectif analysé  : {len(ages):,} usagers")
print(f"Moyenne (µ)       : {mu:.2f} ans")
print(f"Écart-type (σ)    : {sigma:.2f} ans")
print(f"Médiane           : {mediane:.2f} ans")
print(f"Asymétrie (Skew)  : {asymetrie:.2f} (positif = décalé vers les jeunes)")
print(f"Kurtosis          : {aplatissement:.2f}")

# 4. Tracé du graphique
plt.figure(figsize=(10, 6))

# Histogramme de densité réelle
count, bins, _ = plt.hist(
    ages, bins=35, density=True, alpha=0.6, color="#3498db", 
    edgecolor="white", label="Distribution réelle observée"
)

# Courbe théorique de la Loi Normale N(µ, σ)
x = np.linspace(0, 105, 300)
plt.plot(x, norm.pdf(x, mu, sigma), color="#e74c3c", linewidth=2.5, 
         label=f"Loi Normale théorique N({mu:.1f}, {sigma:.1f})")

# Lignes verticales pour Moyenne et Médiane
plt.axvline(mu, color="#c0392b", linestyle="--", linewidth=2, label=f"Moyenne = {mu:.1f} ans")
plt.axvline(mediane, color="#27ae60", linestyle="-", linewidth=2, label=f"Médiane = {mediane:.1f} ans")

plt.title("Ajustement de la Loi Normale sur l'Âge des Usagers (BAAC 2025)", fontsize=13, fontweight="bold")
plt.xlabel("Âge de l'usager (années)")
plt.ylabel("Densité de probabilité")
plt.legend(loc="upper right", frameon=True)
plt.grid(True, linestyle="--", alpha=0.5)

plt.tight_layout()
fichier_sortie = DOSSIER_FIG / "05_loi_normale_age.png"
plt.savefig(fichier_sortie, dpi=300)
plt.close()

print("\n" + "=" * 70)
print(f"✓ Graphique généré avec succès dans : {fichier_sortie}")
print("=" * 70)
