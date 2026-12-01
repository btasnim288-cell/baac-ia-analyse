"""
Graphiques pour toutes les années (2020-2025)
Entrée : data/processed/baac_clean.csv
Sorties : docs/figures/08_*.png + data/processed/resume_par_annee.csv
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "data" / "processed" / "baac_clean.csv"
FIG = BASE_DIR / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

cols = ["num_acc", "annee_fichier", "mois", "heure", "catu", "catv", "age",
        "lat", "long", "metropole", "tue", "grave"]
df = pd.read_csv(SRC, sep=";", usecols=cols, low_memory=False)
annees = sorted(df["annee_fichier"].unique())
plt.rcParams.update({"figure.dpi": 100, "axes.grid": True, "grid.alpha": 0.3})


def sauver(nom):
    plt.tight_layout()
    plt.savefig(FIG / nom, dpi=200)
    plt.close()
    print("✓", nom)


# ---------- Résumé chiffré ----------
resume = df.groupby("annee_fichier").agg(
    accidents=("num_acc", "nunique"), usagers=("num_acc", "size"),
    tues=("tue", "sum"), graves=("grave", "sum"))
resume["part_graves"] = (resume["graves"] / resume["usagers"]).round(4)
resume.to_csv(BASE_DIR / "data" / "processed" / "resume_par_annee.csv", sep=";")
print(resume)

# ---------- 1. Volumes par année ----------
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
for ax, (col, titre) in zip(axes.ravel(), [
        ("accidents", "Accidents corporels"), ("usagers", "Usagers impliqués"),
        ("tues", "Usagers tués"), ("graves", "Usagers graves (tués + hospitalisés)")]):
    ax.bar(resume.index.astype(str), resume[col])
    ax.bar_label(ax.containers[0], labels=[f"{v:,}" for v in resume[col]], fontsize=8)
    ax.set_title(titre)
plt.suptitle("Évolution annuelle 2020-2025", fontweight="bold")
sauver("08_01_volumes_par_annee.png")

# ---------- 2. Part de graves par année ----------
plt.figure(figsize=(8, 4.5))
plt.plot(resume.index.astype(str), resume["part_graves"] * 100, marker="o")
plt.title("Part d'usagers graves par année (%)")
plt.ylabel("%")
sauver("08_02_part_graves.png")

# ---------- 3. Accidents par mois, une courbe par année ----------
acc = df.drop_duplicates("num_acc")
acc.groupby(["mois", "annee_fichier"]).size().unstack().plot(
    marker="o", figsize=(10, 5), colormap="tab10")
plt.title("Accidents par mois")
plt.xlabel("Mois"); plt.ylabel("Nombre d'accidents"); plt.xticks(range(1, 13))
plt.legend(title="Année")
sauver("08_03_accidents_par_mois.png")

# ---------- 4. Part de graves selon l'heure ----------
df.groupby(["heure", "annee_fichier"])["grave"].mean().unstack().plot(
    marker=".", figsize=(10, 5), colormap="tab10")
plt.title("Part d'usagers graves selon l'heure")
plt.xlabel("Heure"); plt.ylabel("Part de graves"); plt.xticks(range(0, 24, 2))
plt.legend(title="Année")
sauver("08_04_graves_par_heure.png")

# ---------- 5. Tués par catégorie d'usager ----------
df["cat_usager"] = df["catu"].map({1: "Conducteur", 2: "Passager", 3: "Piéton"}).fillna("Autre")
df.pivot_table(index="cat_usager", columns="annee_fichier", values="tue",
               aggfunc="sum").plot.bar(figsize=(10, 5), colormap="tab10", rot=0)
plt.title("Usagers tués par catégorie d'usager")
plt.xlabel(""); plt.ylabel("Tués"); plt.legend(title="Année")
sauver("08_05_tues_par_usager.png")

# ---------- 6. Tués par type de véhicule (regroupé) ----------
# Regroupement à vérifier dans la description ONISR des bases de données.
groupes = {1: "Vélo", 80: "Vélo", 50: "Trottinette / EDP", 60: "Trottinette / EDP",
           2: "Deux-roues motorisé", 30: "Deux-roues motorisé", 31: "Deux-roues motorisé",
           32: "Deux-roues motorisé", 33: "Deux-roues motorisé", 34: "Deux-roues motorisé",
           41: "Deux-roues motorisé", 42: "Deux-roues motorisé", 43: "Deux-roues motorisé",
           3: "Voiture", 7: "Voiture", 10: "Utilitaire / poids lourd", 13: "Utilitaire / poids lourd",
           14: "Utilitaire / poids lourd", 15: "Utilitaire / poids lourd",
           16: "Utilitaire / poids lourd", 17: "Utilitaire / poids lourd",
           37: "Transport en commun", 38: "Transport en commun",
           39: "Transport en commun", 40: "Transport en commun"}
df["groupe_veh"] = df["catv"].map(groupes).fillna("Autre / inconnu")
tab = df.pivot_table(index="groupe_veh", columns="annee_fichier", values="tue", aggfunc="sum")
tab.loc[tab.sum(axis=1).sort_values(ascending=False).index].plot.bar(
    figsize=(11, 5.5), colormap="tab10", rot=30)
plt.title("Usagers tués par type de véhicule")
plt.xlabel(""); plt.ylabel("Tués"); plt.legend(title="Année")
sauver("08_06_tues_par_vehicule.png")

# ---------- 7. Part de graves par tranche d'âge ----------
df["tranche_age"] = pd.cut(df["age"], [-1, 14, 17, 24, 44, 64, 120],
                           labels=["0-14", "15-17", "18-24", "25-44", "45-64", "65+"])
df.groupby(["tranche_age", "annee_fichier"], observed=True)["grave"].mean().unstack().plot.bar(
    figsize=(10, 5), colormap="tab10", rot=0)
plt.title("Part d'usagers graves selon l'âge")
plt.xlabel("Tranche d'âge"); plt.ylabel("Part de graves"); plt.legend(title="Année")
sauver("08_07_graves_par_age.png")

# ---------- 8. Cartes des accidents graves (métropole), une par année ----------
carte = df[(df["metropole"] == 1) & (df["grave"] == 1)].drop_duplicates("num_acc")
carte = carte.dropna(subset=["lat", "long"])
fig, axes = plt.subplots(2, 3, figsize=(15, 9))
for ax, a in zip(axes.ravel(), annees):
    d = carte[carte["annee_fichier"] == a]
    ax.scatter(d["long"], d["lat"], s=1, alpha=0.4)
    ax.set_title(f"{a} ({len(d):,} accidents graves)")
    ax.set_aspect(1 / np.cos(np.radians(46.5)))
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
plt.suptitle("Accidents avec au moins un usager grave (France métropolitaine)", fontweight="bold")
sauver("08_08_cartes_par_annee.png")

print("\n✅ Figures dans", FIG)