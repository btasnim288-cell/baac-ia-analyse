import pandas as pd
from statsmodels.tsa.stattools import adfuller


from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


fichier = "data/processed/baac_clean.csv"
colonnes = pd.read_csv(fichier, sep=";", nrows=0).columns
col_an = next((c for c in ["annee", "an"] if c in colonnes), None)
if col_an is None or "mois" not in colonnes or "num_acc" not in colonnes:
    raise SystemExit(f"Colonne introuvable. Colonnes : {list(colonnes)}")

df = pd.read_csv(fichier, sep=";", usecols=["num_acc", col_an, "mois"])

# Nombre d'accidents distincts par mois (une ligne = un usager)
mensuel = df.groupby([col_an, "mois"])["num_acc"].nunique()
mensuel.index = pd.to_datetime(
    [f"{int(a)}-{int(m):02d}-01" for a, m in mensuel.index]
)
serie = mensuel.sort_index().asfreq("MS")
print(f"{len(serie)} mois, de {serie.index[0]:%Y-%m} à {serie.index[-1]:%Y-%m}")
print(f"Mois manquants : {serie.isna().sum()}")


def test_adf(serie, nom, seuil=0.05):
    resultat = adfuller(serie.dropna(), autolag="AIC")
    print(f"\n--- {nom} ---")
    print("H0 : racine unitaire (série non stationnaire)")
    print("H1 : série stationnaire")
    print(f"Statistique ADF : {resultat[0]:.4f}")
    print(f"p-value         : {resultat[1]:.4f}")
    if resultat[1] < seuil:
        print("Conclusion : on rejette H0, série considérée stationnaire.")
    else:
        print("Conclusion : on ne rejette pas H0, stationnarité non démontrée.")
    return resultat[1]


p = test_adf(serie, "Série d'origine")
if p >= 0.05:
    test_adf(serie.diff(), "Après une différence")











fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
series = [(serie, "Série d'origine"), (serie.diff(), "Après une différence")]

for ax, (s, titre) in zip(axes, series):
    ax.plot(s, label="Série")
    ax.plot(s.rolling(12).mean(), color="red", label="Moyenne mobile (12 mois)")
    ax.plot(s.rolling(12).std(), color="green", label="Écart-type mobile (12 mois)")
    ax.set_title(titre)
    ax.set_ylabel("Accidents par mois")
    ax.grid(alpha=0.3)
    ax.legend()

plt.tight_layout()
Path("docs/figures").mkdir(parents=True, exist_ok=True)
plt.savefig("docs/figures/12_stationnarite.png", dpi=150)
plt.close()
print("Graphique enregistré.")