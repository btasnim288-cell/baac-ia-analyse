"""Loi normale sur l'âge des usagers, toutes années BAAC.

À lancer depuis la racine du projet :
    python src/loi_normale_age_toutes_annees.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

FICHIER = Path("data/processed/baac_clean.csv")
SORTIE = Path("docs/figures")


def trouver(colonnes, candidats):
    for nom in candidats:
        if nom in colonnes:
            return nom
    sys.exit(f"Colonne introuvable parmi {candidats}.\nColonnes du fichier : {list(colonnes)}")


colonnes = pd.read_csv(FICHIER, sep=";", nrows=0).columns
col_age = trouver(colonnes, ["age", "age_usager"])
col_an = trouver(colonnes, ["annee", "an", "annee_acc"])

df = pd.read_csv(FICHIER, sep=";", usecols=[col_age, col_an])
df = df.apply(pd.to_numeric, errors="coerce")
total = len(df)
df = df.dropna()
df = df[df[col_age].between(0, 110)]
df[col_an] = df[col_an].astype(int)
annees = sorted(df[col_an].unique())
periode = f"{annees[0]}-{annees[-1]}"
print(f"Lignes : {total} | âges exploitables : {len(df)} | années : {annees}")

# Tableau de contrôle par année
stats = df.groupby(col_an)[col_age].agg(["count", "mean", "median", "std", "min", "max"])
print(stats.round(2).to_string())

SORTIE.mkdir(parents=True, exist_ok=True)
bins = np.arange(0, 112, 3)


def tracer(ax, ages, titre):
    mu, sigma = ages.mean(), ages.std()
    x = np.linspace(0, 110, 500)
    pdf = np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))
    ax.hist(ages, bins=bins, density=True, color="#85c1e9", edgecolor="white",
            label="Distribution réelle observée")
    ax.plot(x, pdf, color="#e74c3c", lw=2.5, label=f"Loi normale N({mu:.1f}, {sigma:.1f})")
    ax.axvline(mu, color="#c0392b", ls="--", label=f"Moyenne = {mu:.1f} ans")
    ax.axvline(ages.median(), color="#27ae60", label=f"Médiane = {ages.median():.1f} ans")
    ax.set_title(titre, fontweight="bold")
    ax.set_xlabel("Âge de l'usager (années)")
    ax.set_ylabel("Densité de probabilité")
    ax.grid(ls="--", alpha=0.4)
    ax.legend(fontsize=8)


# Figure 1 : toutes les années réunies
fig, ax = plt.subplots(figsize=(11, 6))
tracer(ax, df[col_age], f"Ajustement de la loi normale sur l'âge des usagers (BAAC {periode})")
fig.tight_layout()
fig.savefig(SORTIE / "05_loi_normale_age_toutes_annees.png", dpi=150)
plt.close(fig)

# Figure 2 : une vignette par année, mêmes échelles
ncols = 3
nrows = int(np.ceil(len(annees) / ncols))
fig, axes = plt.subplots(nrows, ncols, figsize=(18, 5 * nrows),
                         sharex=True, sharey=True, squeeze=False)
for ax, an in zip(axes.flat, annees):
    tracer(ax, df.loc[df[col_an] == an, col_age], f"BAAC {an}")
for ax in axes.flat[len(annees):]:
    ax.remove()
fig.tight_layout()
fig.savefig(SORTIE / "05_loi_normale_age_par_annee.png", dpi=150)
plt.close(fig)

print(f"Figures enregistrées dans {SORTIE}")