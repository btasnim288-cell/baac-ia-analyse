"""
Consolidation 2020-2025 à partir de VOS fichiers nettoyés (data/processed/<année>/nettoye/).
Sortie : data/processed/baac_usagers_complet.csv  (même format que 03b : 03c s'applique ensuite)
"""
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ANNEES = range(2020, 2026)
TABLES = ["caracteristiques", "lieux", "vehicules", "usagers"]
OUT = BASE / "data" / "processed" / "baac_usagers_complet.csv"


def lire(table, annee):
    f = BASE / "data" / "processed" / str(annee) / "nettoye" / f"{table}_{annee}.csv"
    df = pd.read_csv(f, sep=";", dtype=str, encoding="utf-8-sig", low_memory=False)
    df.columns = df.columns.str.strip().str.lower().str.replace("\ufeff", "", regex=False)
    if "accident_id" in df.columns and "num_acc" not in df.columns:
        df = df.rename(columns={"accident_id": "num_acc"})
    df["annee_fichier"] = annee
    return df


donnees = {}
for t in TABLES:
    donnees[t] = pd.concat([lire(t, a) for a in ANNEES], ignore_index=True, sort=False)
    print(f"{t}: {len(donnees[t]):,} lignes")

# --- Caractéristiques : coordonnées en nombres (virgule -> point) et date ---
car = donnees["caracteristiques"].drop(columns=["accident_id", "gps", "annee_fichier"],
                                       errors="ignore")
for c in ("lat", "long"):
    car[c] = pd.to_numeric(car[c].str.replace(",", ".", regex=False), errors="coerce")
car["date"] = pd.to_datetime(
    dict(year=pd.to_numeric(car["an"], errors="coerce"),
         month=pd.to_numeric(car["mois"], errors="coerce"),
         day=pd.to_numeric(car["jour"], errors="coerce")),
    errors="coerce").dt.strftime("%Y-%m-%d")

# --- Lieux : une ligne par accident, en privilégiant une vitesse autorisée valide ---
lieux = donnees["lieux"].drop(columns=["annee_fichier"])
vma = pd.to_numeric(lieux["vma"].str.replace(",", ".", regex=False), errors="coerce")
lieux = (lieux.assign(_ko=(~vma.between(10, 130)).astype(int))
              .sort_values("_ko", kind="stable")
              .drop_duplicates("num_acc", keep="first")
              .drop(columns="_ko"))

# --- Véhicules ---
veh = (donnees["vehicules"].drop(columns=["annee_fichier", "num_veh"], errors="ignore")
       .drop_duplicates(["num_acc", "id_vehicule"]))

# --- Fusion : un usager par ligne ---
usg = donnees["usagers"]
full = (usg.merge(car, on="num_acc", how="left")
           .merge(lieux, on="num_acc", how="left")
           .merge(veh, on=["num_acc", "id_vehicule"], how="left"))
assert len(full) == len(usg), "La fusion a dupliqué ou perdu des usagers"

full.to_csv(OUT, sep=";", index=False, encoding="utf-8")
print(f"\n✅ {len(full):,} usagers, {full['num_acc'].nunique():,} accidents -> {OUT.name}")
print("Tués par année :")
print(full[full["grav"] == "2"].groupby("annee_fichier").size().to_string())