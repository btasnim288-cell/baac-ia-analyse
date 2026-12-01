from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

fichier = "data/processed/baac_clean.csv"
sortie = Path("docs/figures")
sortie.mkdir(parents=True, exist_ok=True)

colonnes = pd.read_csv(fichier, sep=";", nrows=0).columns
col_age = next((c for c in ["age", "age_usager"] if c in colonnes), None)
col_an = next((c for c in ["annee", "an", "annee_acc"] if c in colonnes), None)
if col_age is None or col_an is None:
    raise SystemExit(f"Colonne introuvable. Colonnes : {list(colonnes)}")

df = pd.read_csv(fichier, sep=";", usecols=[col_age, col_an])
df = df.apply(pd.to_numeric, errors="coerce").dropna()
df = df[df[col_age].between(0, 110)]
df[col_an] = df[col_an].astype(int)
annees = sorted(df[col_an].unique())
print(df.groupby(col_an)[col_age].agg(["count", "mean", "median", "std"]).round(2))

def tracer(ax, ages, titre):
    mu, sigma = ages.mean(), ages.std()
    x = np.linspace(0, 110, 500)
    y = np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))
    ax.hist(ages, bins=np.arange(0, 112, 3), density=True,
            color="#85c1e9", edgecolor="white", label="Observé")
    ax.plot(x, y, color="red", label=f"N({mu:.1f}, {sigma:.1f})")
    ax.axvline(mu, color="darkred", ls="--", label=f"Moyenne = {mu:.1f}")
    ax.axvline(ages.median(), color="green", label=f"Médiane = {ages.median():.1f}")
    ax.set(title=titre, xlabel="Âge", ylabel="Densité")
    ax.legend(fontsize=8)

fig, ax = plt.subplots(figsize=(11, 6))
tracer(ax, df[col_age], f"Âge des usagers, BAAC {annees[0]}-{annees[-1]}")
fig.tight_layout()
fig.savefig(sortie / "05_loi_normale_age_toutes_annees.png", dpi=150)

lignes = (len(annees) + 2) // 3
fig, axes = plt.subplots(lignes, 3, figsize=(18, 5 * lignes),
                         sharex=True, sharey=True, squeeze=False)
for ax, an in zip(axes.flat, annees):
    tracer(ax, df.loc[df[col_an] == an, col_age], f"BAAC {an}")
for ax in axes.flat[len(annees):]:
    ax.remove()
fig.tight_layout()
fig.savefig(sortie / "05_loi_normale_age_par_annee.png", dpi=150)
print("Figures enregistrées.")