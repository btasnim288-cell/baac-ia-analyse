import io
from pathlib import Path
import pandas as pd
from statsmodels.tsa.stattools import adfuller
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent
fichier = BASE / "data" / "processed" / "baac_clean.csv"
sortie = BASE / "docs" / "figures" / "12_stationnarite.png"

colonnes = pd.read_csv(fichier, sep=";", nrows=0).columns
col_an = next((c for c in ["annee_fichier", "annee", "an"] if c in colonnes), None)
if col_an is None or "mois" not in colonnes or "num_acc" not in colonnes:
    raise SystemExit(f"Colonne introuvable. Colonnes : {list(colonnes)}")

df = pd.read_csv(fichier, sep=";", usecols=["num_acc", col_an, "mois"])

mensuel = df.groupby([col_an, "mois"])["num_acc"].nunique()
mensuel.index = pd.to_datetime([f"{int(a)}-{int(m):02d}-01" for a, m in mensuel.index])
serie = mensuel.sort_index().asfreq("MS")
print(f"{len(serie)} mois, de {serie.index[0]:%Y-%m} à {serie.index[-1]:%Y-%m} | manquants : {serie.isna().sum()}")


def test_adf(s, nom, seuil=0.05):
    res = adfuller(s.dropna(), autolag="AIC")
    stat, pval = res[0], res[1]
    etat = "Stationnaire (rejet H0)" if pval < seuil else "Non stationnaire (H0 non rejetée)"
    print(f"\n--- {nom} ---")
    print(f"Statistique ADF : {stat:.4f} | p-value : {pval:.4f} -> {etat}")
    return stat, pval, etat


series = [
    (serie, "Série d'origine"),
    (serie.diff(), "Différenciation régulière (d=1)"),
    (serie.diff(12), "Différenciation saisonnière (D=1, s=12)"),
]

fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
for ax, (s, titre) in zip(axes, series):
    stat, pval, etat = test_adf(s, titre)
    ax.plot(s, label="Série")
    ax.plot(s.rolling(12).mean(), color="red", label="Moyenne mobile (12 mois)")
    ax.plot(s.rolling(12).std(), color="green", label="Écart-type mobile (12 mois)")
    ax.set_title(f"{titre}  —  ADF = {stat:.3f}, p = {pval:.4f} ({etat})")
    ax.set_ylabel("Accidents / mois")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper right")

plt.tight_layout()
sortie.parent.mkdir(parents=True, exist_ok=True)
buf = io.BytesIO()
plt.savefig(buf, format="png", dpi=150)
plt.close()
sortie.write_bytes(buf.getvalue())
print(f"\nGraphique enregistré -> {sortie}")