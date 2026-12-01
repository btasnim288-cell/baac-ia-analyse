"""
Consolidation des donnÃ©es BAAC 2020-2024
EntrÃ©e : data/raw/<annÃ©e>/<table>_<annÃ©e>.csv
Sortie : data/processed/<table>.csv + baac_usagers_complet.csv
"""
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW = BASE_DIR / "data" / "raw"
OUT = BASE_DIR / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

ANNEES = range(2020, 2026)
TABLES = ["caracteristiques", "lieux", "vehicules", "usagers"]


def lire_csv(chemin: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(chemin, encoding=enc) as f:
                entete = f.readline()
            sep = ";" if entete.count(";") >= entete.count(",") else ","
            df = pd.read_csv(chemin, sep=sep, dtype=str, encoding=enc, low_memory=False)
            break
        except UnicodeDecodeError:
            continue
    df.columns = df.columns.str.strip().str.lower().str.replace("\ufeff", "", regex=False)
    df["num_acc"] = (df["num_acc"] if "num_acc" in df.columns else df["accident_id"]).str.strip()
    return df


def charger_table(table: str) -> pd.DataFrame:
    morceaux = []
    for annee in ANNEES:
        f = RAW / str(annee) / f"{table}_{annee}.csv"
        if not f.exists():
            print(f"  âš ï¸  manquant : {f.name}")
            continue
        df = lire_csv(f)
        df["annee_fichier"] = int(annee)
        morceaux.append(df)
        print(f"  {f.name}: {len(df):,} lignes, {df.shape[1]} colonnes")
    return pd.concat(morceaux, ignore_index=True, sort=False)


donnees = {}
for t in TABLES:
    print(f"\n== {t} ==")
    donnees[t] = charger_table(t)

# --- Nettoyages de base ---
car = donnees["caracteristiques"]
for c in ("lat", "long"):
    if c in car:
        car[c] = pd.to_numeric(car[c].str.replace(",", ".", regex=False), errors="coerce")
car["an"] = pd.to_numeric(car["an"], errors="coerce")
car.loc[car["an"] < 100, "an"] += 2000
car["date"] = pd.to_datetime(
    dict(year=car["an"],
         month=pd.to_numeric(car["mois"], errors="coerce"),
         day=pd.to_numeric(car["jour"], errors="coerce")),
    errors="coerce")

usg = donnees["usagers"]
usg["grav"] = pd.to_numeric(usg["grav"], errors="coerce")
usg["an_nais"] = pd.to_numeric(usg["an_nais"], errors="coerce")

# --- Sauvegarde des tables consolidÃ©es ---
for t, df in donnees.items():
    df.to_csv(OUT / f"{t}.csv", index=False, sep=";", encoding="utf-8")
    print(f"SauvegardÃ© : {t}.csv ({len(df):,} lignes)")

# --- Table de travail : 1 ligne par usager ---
lieux = donnees["lieux"].drop(columns=["annee_fichier"]); _v = pd.to_numeric(lieux["vma"], errors="coerce"); lieux = lieux.assign(_ko=(~_v.between(10, 130)).astype(int)).sort_values("_ko", kind="stable").drop_duplicates(subset="num_acc", keep="first").drop(columns="_ko")
car_ = car.drop(columns=["annee_fichier"])
veh = donnees["vehicules"].drop(columns=["annee_fichier", "num_veh"], errors="ignore").drop_duplicates(subset=["num_acc", "id_vehicule"])

full = (usg
        .merge(car_, on="num_acc", how="left")
        .merge(lieux, on="num_acc", how="left")
        .merge(veh, on=["num_acc", "id_vehicule"], how="left"))

full["age"] = full["an"] - full["an_nais"]
full["tue"] = (full["grav"] == 2).astype(int)
full["grave"] = full["grav"].isin([2, 3]).astype(int)   # tuÃ© ou hospitalisÃ©

full.to_csv(OUT / "baac_usagers_complet.csv", index=False, sep=";", encoding="utf-8")

print(f"\nâœ… Table complÃ¨te : {len(full):,} usagers, {full['num_acc'].nunique():,} accidents")
print(full.groupby("annee_fichier", dropna=False)[["tue", "grave"]].sum()); print("lignes:", len(full), "| usagers:", len(usg)); print("an manquant:", full["an"].isna().sum())


