"""
Nettoyage des données BAAC consolidées (2020-2025)
Entrée : data/processed/baac_usagers_complet.csv
Sortie : data/processed/baac_clean.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "data" / "processed" / "baac_usagers_complet.csv"
DST = BASE_DIR / "data" / "processed" / "baac_clean.csv"

df = pd.read_csv(SRC, sep=";", dtype=str, low_memory=False)
print(f"Lignes lues : {len(df):,} | colonnes : {df.shape[1]}")

# 1. Colonnes parasites ou inutilisables (texte libre, doublons)
inutiles = ["accident_id", "gps", "adr", "voie", "v1", "v2", "pr", "pr1", "id_usager"]
df = df.drop(columns=[c for c in inutiles if c in df.columns])

# 2. Espaces et codes "non renseigné" -> NaN
for c in df.columns:
    df[c] = df[c].str.strip()
df = df.replace({"-1": np.nan, "": np.nan, "nan": np.nan, "NaN": np.nan, "N/A": np.nan})

# 3. Conversion numérique
num_cols = ["jour", "mois", "an", "lum", "agg", "int", "atm", "col", "lat", "long",
            "catr", "circ", "nbv", "vosp", "prof", "plan", "surf", "infra", "situ", "vma",
            "senc", "catv", "obs", "obsm", "choc", "manv", "motor", "occutc",
            "place", "catu", "grav", "sexe", "an_nais", "trajet",
            "secu1", "secu2", "secu3", "locp", "etatp"]
for c in num_cols:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")

# 4. Date et heure
df["date"] = pd.to_datetime(df["date"], errors="coerce")
df["jour_semaine"] = df["date"].dt.dayofweek
df["weekend"] = df["jour_semaine"].isin([5, 6]).astype(int)
digits = df["hrmn"].str.replace(r"\D", "", regex=True)
digits = digits.where(digits.str.len() > 0).str.zfill(4)
df["heure"] = pd.to_numeric(digits.str[:2], errors="coerce")
df.loc[~df["heure"].between(0, 23), "heure"] = np.nan
df = df.drop(columns=["hrmn"])

# 5. Âge
df["age"] = df["an"] - df["an_nais"]
df.loc[(df["age"] < 0) | (df["age"] > 105), "age"] = np.nan

# 6. Coordonnées GPS
metro = ~df["dep"].fillna("").str.startswith(("97", "98"))
df["metropole"] = metro.astype(int)
hors_metro = metro & ~(df["lat"].between(41, 52) & df["long"].between(-6, 10))
df.loc[hors_metro, ["lat", "long"]] = np.nan
df.loc[(df["lat"] == 0) & (df["long"] == 0), ["lat", "long"]] = np.nan

# 7. Valeurs aberrantes route
df.loc[~df["vma"].between(10, 130), "vma"] = np.nan
df.loc[~df["nbv"].between(0, 12), "nbv"] = np.nan

# 8. Cible : gravité
avant = len(df)
df = df[df["grav"].isin([1, 2, 3, 4])].copy()
print(f"Lignes sans gravité valide supprimées : {avant - len(df):,}")
df["tue"] = (df["grav"] == 2).astype(int)
df["grave"] = df["grav"].isin([2, 3]).astype(int)

# 9. Doublons : signalés, conservés
print(f"Lignes strictement identiques : {df.duplicated().sum():,} (conservées)")

# 10. Colonnes trop vides (> 60 %), hors coordonnées
manq = df.isna().mean().sort_values(ascending=False)
trop_vides = [c for c in manq[manq > 0.6].index if c not in ("lat", "long")]
if trop_vides:
    print("Colonnes supprimées (> 60 % manquant) :", trop_vides)
    df = df.drop(columns=trop_vides)

print("\nValeurs manquantes restantes (%, top 12) :")
print((df.isna().mean().sort_values(ascending=False).head(12) * 100).round(1))

df.to_csv(DST, index=False, sep=";", encoding="utf-8")
print(f"\n✅ {len(df):,} lignes, {df.shape[1]} colonnes -> {DST.name}")
print("\nPart d'usagers graves par année :")
print(df.groupby("annee_fichier")["grave"].agg(["sum", "mean"]).round(3))