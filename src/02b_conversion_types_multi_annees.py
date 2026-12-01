"""
Conversion des types - BAAC 2020-2025 (version multi-annÃ©es de votre script 2025)
EntrÃ©e  : data/raw/<annÃ©e>/<table>_<annÃ©e>.csv
Sorties : data/processed/<annÃ©e>/types_multi/<table>_<annÃ©e>_types.csv
          data/processed/rapport_conversion_global.csv
"""
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ANNEES = range(2020, 2026)
TABLES = ["caracteristiques", "lieux", "usagers", "vehicules"]

# Colonnes Ã  conserver comme identifiants ou texte
COLONNES_TEXTE = {
    "caracteristiques": ["Num_Acc", "dep", "com", "adr", "hrmn"],
    "lieux": ["Num_Acc", "voie", "v2", "nbv"],
    "usagers": ["Num_Acc", "id_usager", "id_vehicule", "num_veh", "actp"],
    "vehicules": ["Num_Acc", "id_vehicule", "num_veh"],
}
# Colonnes pouvant contenir des dÃ©cimales
COLONNES_DECIMALES = {
    "caracteristiques": ["lat", "long"],
    "lieux": ["lartpc", "larrout"],
}
# Variantes de noms selon les annÃ©es (2022 : Accident_Id)
RENOMMAGE = {"Accident_Id": "Num_Acc"}

rapports = []

for annee in ANNEES:
    sortie = BASE_DIR / "data" / "processed" / str(annee) / "types_multi"
    sortie.mkdir(parents=True, exist_ok=True)
    print(f"\n========== ANNÃ‰E {annee} ==========")

    for nom in TABLES:
        fichier = BASE_DIR / "data" / "raw" / str(annee) / f"{nom}_{annee}.csv"
        if not fichier.exists():
            print(f"  âš ï¸ manquant : {fichier.name}")
            continue

        df = pd.read_csv(fichier, sep=";", dtype="string", encoding="utf-8-sig")
        df.columns = df.columns.str.strip().str.replace("\ufeff", "", regex=False)
        df = df.rename(columns=RENOMMAGE)
        for c in df.columns:
            df[c] = df[c].str.strip()

        texte = COLONNES_TEXTE[nom]
        decimales = COLONNES_DECIMALES.get(nom, [])

        for col in df.columns:
            if col in texte:
                continue

            # Nettoyage des espaces dans PR et PR1
            if nom == "lieux" and col in ("pr", "pr1"):
                df[col] = (df[col].str.replace(" ", "", regex=False)
                                  .str.replace("\u00a0", "", regex=False))

            valeurs = pd.to_numeric(df[col].str.replace(",", ".", regex=False),
                                    errors="coerce")
            invalides = int((df[col].notna() & valeurs.isna()).sum())

            if col in decimales:
                df[col] = valeurs.astype("Float64")
                type_final = "DÃ©cimal"
            else:
                non_entieres = int((valeurs.notna() & (valeurs % 1 != 0)).sum())
                if non_entieres == 0:
                    df[col] = valeurs.astype("Int64")
                    type_final = "Entier"
                else:
                    df[col] = valeurs.astype("Float64")
                    type_final = "DÃ©cimal"

            rapports.append({"annee": annee, "table": nom, "colonne": col,
                             "type_final": type_final, "valeurs_invalides": invalides,
                             "valeurs_manquantes": int(df[col].isna().sum())})

        # Date et heure (tolÃ¨re "15:35" et "1535")
        if nom == "caracteristiques":
            df["date_accident"] = pd.to_datetime(
                {"year": df["an"], "month": df["mois"], "day": df["jour"]},
                errors="coerce")
            h = df["hrmn"].str.replace(r"\D", "", regex=True)
            h = h.mask(h.str.len().fillna(0) == 0).str.zfill(4)
            heure = pd.to_datetime(h.str[:2] + ":" + h.str[2:4],
                                   format="%H:%M", errors="coerce")
            df["heure_accident"] = heure.dt.strftime("%H:%M").astype("string")

        df.to_csv(sortie / f"{nom}_{annee}_types.csv", sep=";", index=False,
                  encoding="utf-8-sig")
        print(f"  {nom}: {len(df):,} lignes, {df.shape[1]} colonnes")

# ------------------------------------------------------------------
# Rapports
# ------------------------------------------------------------------
rapport = pd.DataFrame(rapports)
rapport.to_csv(BASE_DIR / "data" / "processed" / "rapport_conversion_global.csv",
               sep=";", index=False, encoding="utf-8-sig")

print("\n========== VALEURS NON CONVERTIBLES (invalides > 0) ==========")
inv = rapport[rapport["valeurs_invalides"] > 0]
print(inv.to_string(index=False) if len(inv) else "aucune")

types = rapport.pivot_table(index=["table", "colonne"], columns="annee",
                            values="type_final", aggfunc="first")
print("\n========== COLONNES DONT LE TYPE CHANGE SELON L'ANNÃ‰E ==========")
diff = types[types.nunique(axis=1) > 1]
print(diff.to_string() if len(diff) else "aucune")

print("\n========== COLONNES ABSENTES DE CERTAINES ANNÃ‰ES ==========")
abs_ = types[types.isna().any(axis=1)]
print(abs_.to_string() if len(abs_) else "aucune")

print("\nâœ… TerminÃ© : data/processed/<annÃ©e>/types_multi/")
