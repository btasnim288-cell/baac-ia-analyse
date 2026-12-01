"""
PrÃ©paration de la table pour la modÃ©lisation
EntrÃ©e : data/processed/baac_clean.csv
Sortie : data/processed/baac_modele.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "data" / "processed" / "baac_clean.csv"
DST = BASE_DIR / "data" / "processed" / "baac_modele.csv"

df = pd.read_csv(SRC, sep=";", low_memory=False, dtype={"dep": str, "com": str, "actp": str})
print(f"Lignes lues : {len(df):,} | colonnes : {df.shape[1]}")

# 1. Variables propres aux piÃ©tons : "sans objet" pour les autres usagers
pieton = df["catu"] == 3
df["locp"] = df["locp"].where(pieton, 0)
df["actp"] = df["actp"].where(pieton, "0")
df["locp"] = df["locp"].fillna(99)          # piÃ©ton, mais non renseignÃ©
df["actp"] = df["actp"].fillna("99")

# 2. Ã‰quipements de sÃ©curitÃ© : manquant = non renseignÃ© / sans objet
for c in ("secu1", "secu2"):
    if c in df:
        df[c] = df[c].fillna(99)

# 3. Variables numÃ©riques : mÃ©diane + indicateur de valeur imputÃ©e
for c in ("age", "vma", "nbv", "heure"):
    if c in df:
        df[f"{c}_manquant"] = df[c].isna().astype(int)
        df[c] = df[c].fillna(df[c].median())

# 4. Variables catÃ©gorielles : "inconnu" (99)
cat_cols = ["lum", "agg", "int", "atm", "col", "catr", "circ", "vosp", "prof", "plan",
            "surf", "infra", "situ", "senc", "catv", "obs", "obsm", "choc", "manv",
            "motor", "place", "catu", "sexe", "trajet"]
for c in cat_cols:
    if c in df:
        df[c] = df[c].fillna(100).astype(int)

# 5. Variables dÃ©rivÃ©es
df["tranche_age"] = pd.cut(df["age"], [-1, 14, 17, 24, 44, 64, 120],
                           labels=["0-14", "15-17", "18-24", "25-44", "45-64", "65+"])
df["periode"] = pd.cut(df["heure"], [-1, 5, 11, 17, 21, 23],
                       labels=["nuit", "matin", "apres_midi", "soir", "nuit_tardive"])
df["nuit"] = df["heure"].isin(list(range(22, 24)) + list(range(0, 6))).astype(int)

# 6. Suppression des colonnes inutiles ou qui rÃ©vÃ©leraient la cible
a_retirer = ["com", "date", "an_nais", "tue", "grav", "id_vehicule", "num_veh"]
df = df.drop(columns=[c for c in a_retirer if c in df.columns])

# 7. ContrÃ´les
print("\nValeurs manquantes restantes (hors lat/long) :")
manq = df.drop(columns=["lat", "long"], errors="ignore").isna().sum()
print(manq[manq > 0] if (manq > 0).any() else "aucune")

print("\nPart de graves :", round(df["grave"].mean(), 3))
print("Colonnes finales :", list(df.columns))

df.to_csv(DST, index=False, sep=";", encoding="utf-8")
print(f"\nâœ… {len(df):,} lignes, {df.shape[1]} colonnes -> {DST.name}")
