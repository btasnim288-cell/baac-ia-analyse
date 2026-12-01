from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

fichier = "data/processed/baac_clean.csv"
sortie = Path("docs/figures")
sortie.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(fichier, sep=";", usecols=["age", "grav"])
df["age"] = pd.to_numeric(df["age"], errors="coerce")
df = df[df["age"].between(0, 110)].dropna()
print("Valeurs de grav :", df["grav"].unique())

# Boxplot
plt.figure(figsize=(8, 3))
sns.boxplot(x=df["age"], color="lightgreen")
plt.title("Boxplot de l'âge des usagers (BAAC, toutes années)")
plt.xlabel("Âge")
plt.tight_layout()
plt.savefig(sortie / "11_boxplot_age.png", dpi=150)
plt.close()

# Valeurs extrêmes selon la règle IQR
q1, q3 = df["age"].quantile([0.25, 0.75])
bas, haut = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
nb = ((df["age"] < bas) | (df["age"] > haut)).sum()
print(f"Q1={q1}, Q3={q3}, bornes=[{bas}, {haut}], valeurs extrêmes={nb}")

# Diagramme en violon : âge selon la gravité (codes BAAC d'origine)
noms = {1: "Indemne", 4: "Blessé léger", 3: "Hospitalisé", 2: "Tué"}
df["gravite"] = pd.to_numeric(df["grav"], errors="coerce").map(noms)
data = df.dropna(subset=["gravite"])

plt.figure(figsize=(10, 5))
sns.violinplot(data=data, x="gravite", y="age",
               order=list(noms.values()), cut=0)
plt.title("Distribution de l'âge selon la gravité (BAAC, toutes années)")
plt.xlabel("Gravité")
plt.ylabel("Âge")
plt.grid(axis="y", linestyle="--", alpha=0.7)
plt.tight_layout()
plt.savefig(sortie / "11_violon_age_gravite.png", dpi=150)
plt.close()
print("Figures enregistrées.")