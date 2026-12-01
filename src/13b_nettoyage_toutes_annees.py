"""
Nettoyage de toutes les années (2020-2025), table par table
Entrée  : data/processed/<année>/types_multi/<table>_<année>_types.csv   (script 02b)
Sorties : data/processed/<année>/nettoye_multi/<table>_<année>.csv
          data/processed/journal_nettoyage.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ANNEES = range(2020, 2026)
TABLES = ["caracteristiques", "lieux", "usagers", "vehicules"]

IDS = {"Num_Acc", "id_usager", "id_vehicule", "num_veh"}
TEXTE = {"dep", "com", "adr", "voie", "v2", "actp", "hrmn", "date_accident", "heure_accident"}
SANS_MOINS_UN = {"lat", "long"}          # une longitude négative est une valeur légitime
VIDES = {"", "N/A", "nan", "NaN", "<NA>"}

journal = []
verif_tues = {}


def nettoyer(df, nom, annee):
    lig = {"annee": annee, "table": nom, "lignes_entree": len(df)}

    # 1. Espaces, valeurs vides et codes -1 (non renseigné) -> manquant
    n_moins_un = 0
    for c in df.columns:
        df[c] = df[c].str.strip()
        df[c] = df[c].where(~df[c].isin(VIDES))
        if c not in IDS and c not in SANS_MOINS_UN:
            m = df[c].isin({"-1", "-1.0"})
            n_moins_un += int(m.sum())
            df[c] = df[c].where(~m)
    lig["codes_moins_un_vides"] = n_moins_un

    # 2. Conversion numérique (virgule décimale acceptée)
    for c in df.columns:
        if c in IDS or c in TEXTE:
            continue
        df[c] = pd.to_numeric(df[c].str.replace(",", ".", regex=False), errors="coerce")

    # 3. Doublons exacts (conservés pour usagers : deux passagers identiques sont possibles)
    if nom == "usagers":
        lig["doublons_supprimes"] = 0
        lig["identiques_conserves"] = int(df.duplicated().sum())
    else:
        avant = len(df)
        df = df.drop_duplicates()
        lig["doublons_supprimes"] = avant - len(df)

    # 4. Règles par table
    if nom == "caracteristiques":
        metro = ~df["dep"].fillna("").str.startswith(("97", "98"))
        hors = metro & ~(df["lat"].between(41, 52) & df["long"].between(-6, 10))
        zero = (df["lat"] == 0) & (df["long"] == 0)
        lig["gps_invalides_vides"] = int((hors | zero).sum())
        df.loc[hors | zero, ["lat", "long"]] = np.nan

    elif nom == "lieux":
        bad_vma = df["vma"].notna() & ~df["vma"].between(10, 130)
        bad_nbv = df["nbv"].notna() & ~df["nbv"].between(0, 12)
        lig["vma_aberrantes_videes"] = int(bad_vma.sum())
        lig["nbv_aberrants_vides"] = int(bad_nbv.sum())
        df.loc[bad_vma, "vma"] = np.nan
        df.loc[bad_nbv, "nbv"] = np.nan

    elif nom == "usagers":
        avant = len(df)
        df = df[df["grav"].isin([1, 2, 3, 4])].copy()
        lig["grav_invalide_supprimes"] = avant - len(df)
        age = annee - df["an_nais"]
        bad_age = df["an_nais"].notna() & ((age < 0) | (age > 105))
        lig["an_nais_aberrants_vides"] = int(bad_age.sum())
        df.loc[bad_age, "an_nais"] = np.nan
        verif_tues[annee] = int((df["grav"] == 2).sum())

    lig["lignes_sortie"] = len(df)
    journal.append(lig)
    return df


for annee in ANNEES:
    sortie = BASE_DIR / "data" / "processed" / str(annee) / "nettoye_multi"
    sortie.mkdir(parents=True, exist_ok=True)
    print(f"\n=== ANNÉE {annee} ===")
    for nom in TABLES:
        f = (BASE_DIR / "data" / "processed" / str(annee) / "types_multi"
             / f"{nom}_{annee}_types.csv")
        if not f.exists():
            print(f"  ⚠️ manquant : {f.name} (lancez d'abord src/02b_conversion_types_multi_annees.py)")
            continue
        df = pd.read_csv(f, sep=";", dtype=str, encoding="utf-8-sig")
        df = nettoyer(df, nom, annee)
        df.to_csv(sortie / f"{nom}_{annee}.csv", sep=";", index=False, encoding="utf-8-sig")
        print(f"  {nom}: {journal[-1]['lignes_entree']:,} -> {len(df):,} lignes")

j = pd.DataFrame(journal).fillna(0)
for c in j.columns:
    if c not in ("annee", "table"):
        j[c] = j[c].astype(int)
j.to_csv(BASE_DIR / "data" / "processed" / "journal_nettoyage.csv",
         sep=";", index=False, encoding="utf-8-sig")

print("\n=== JOURNAL DE NETTOYAGE ===")
print(j.to_string(index=False))
print("\n=== USAGERS TUÉS PAR ANNÉE (à comparer à baac_clean.csv) ===")
print(pd.Series(verif_tues).to_string())
print("\n✅ Fichiers : data/processed/<année>/nettoye_multi/ | journal : data/processed/journal_nettoyage.csv")