"""
Chaîne de nettoyage de 2025 appliquée à 2020-2024 (règles de 02_preparation.py puis 13_nettoyage_final.py).
2025 est recalculée dans data/processed/_verif_2025 et comparée à votre dossier nettoye (rien n'est écrasé).
Sorties : data/processed/<année>/<table>_<année>.csv et data/processed/<année>/nettoye/<table>_<année>.csv
          data/processed/bilan_chaine_toutes_annees.csv
"""
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ANNEES = range(2020, 2026)
TABLES = ["caracteristiques", "lieux", "usagers", "vehicules"]

# Mêmes colonnes que dans 13_nettoyage_final.py
COLONNES_MINUS1 = {
    "caracteristiques": ["atm"],
    "lieux": ["circ", "vosp", "prof", "pr", "pr1", "plan", "surf", "infra", "situ"],
    "usagers": ["trajet", "secu1", "secu2", "secu3", "locp", "actp", "etatp"],
    "vehicules": ["senc", "obs", "obsm", "choc", "manv", "motor"],
}


def trouver_brut(table, annee):
    court = "caract" if table == "caracteristiques" else table
    for nom in (f"{table}_{annee}.csv", f"{court}-{annee}.csv", f"{court}_{annee}.csv"):
        f = BASE / "data" / "raw" / str(annee) / nom
        if f.exists():
            return f
    raise FileNotFoundError(f"Fichier brut introuvable : {table} {annee}")


def preparer(table, annee, dossier_prep):
    """Reprend 02_preparation.py : espaces, vides -> manquants, doublons exacts, export."""
    df = pd.read_csv(trouver_brut(table, annee), sep=";", encoding="utf-8-sig", dtype="string")
    df.columns = df.columns.str.strip()
    df = df.rename(columns={"Accident_Id": "Num_Acc"})          # seule règle ajoutée (2022)
    for col in df.columns:
        df[col] = df[col].str.strip()
    df = df.replace(r"^\s*$", pd.NA, regex=True)
    if df.columns.duplicated().any():
        raise ValueError(f"Colonnes dupliquées dans {table} {annee}")
    avant = len(df)
    if table != "usagers":  # usagers identiques conserves
        df = df.drop_duplicates().copy()
    doublons = avant - len(df)
    df.to_csv(dossier_prep / f"{table}_{annee}.csv", sep=";", index=False,
              encoding="utf-8-sig", na_rep="")
    return avant, doublons, len(df)


def nettoyer(table, annee, dossier_prep, dossier_net):
    """Reprend 13_nettoyage_final.py : -1 -> manquant sur les colonnes listées."""
    df = pd.read_csv(dossier_prep / f"{table}_{annee}.csv", sep=";", encoding="utf-8-sig",
                     dtype="string", low_memory=False)
    avant, converties = len(df), 0
    for col in COLONNES_MINUS1[table]:
        if col not in df.columns:
            print(f"  ATTENTION {table} {annee} : colonne absente : {col}")
            continue
        m = df[col].str.strip().eq("-1").fillna(False)
        converties += int(m.sum())
        df.loc[m, col] = pd.NA
    assert len(df) == avant
    df.to_csv(dossier_net / f"{table}_{annee}.csv", sep=";", index=False, encoding="utf-8-sig")
    return converties


bilans = []
for annee in ANNEES:
    if annee == 2025:
        racine = BASE / "data" / "processed" / "_verif_2025"
        prep, net = racine / "prep", racine / "nettoye"
    else:
        prep = BASE / "data" / "processed" / str(annee)
        net = prep / "nettoye"
    prep.mkdir(parents=True, exist_ok=True)
    net.mkdir(parents=True, exist_ok=True)
    print(f"\n=== ANNÉE {annee}" + (" (recalculée dans _verif_2025 pour comparaison)" if annee == 2025 else "") + " ===")

    for table in TABLES:
        brut, dbl, fin = preparer(table, annee, prep)
        conv = nettoyer(table, annee, prep, net)
        bilans.append({"annee": annee, "table": table, "lignes_brutes": brut,
                       "doublons_supprimes": dbl, "lignes_finales": fin,
                       "valeurs_minus1_converties": conv})
        print(f"  {table}: {brut:,} -> {fin:,} lignes ({dbl} doublons, {conv:,} valeurs -1 converties)")

bilan = pd.DataFrame(bilans)
bilan.to_csv(BASE / "data" / "processed" / "bilan_chaine_toutes_annees.csv",
             sep=";", index=False, encoding="utf-8-sig")

# ---- Preuve : la chaîne reproduit-elle exactement VOTRE dossier nettoye de 2025 ? ----
print("\n=== COMPARAISON AVEC VOTRE NETTOYAGE 2025 ===")
for table in TABLES:
    a = pd.read_csv(BASE / "data" / "processed" / "2025" / "nettoye" / f"{table}_2025.csv",
                    sep=";", dtype="string", encoding="utf-8-sig", low_memory=False)
    b = pd.read_csv(BASE / "data" / "processed" / "_verif_2025" / "nettoye" / f"{table}_2025.csv",
                    sep=";", dtype="string", encoding="utf-8-sig", low_memory=False)
    if a.shape != b.shape or list(a.columns) != list(b.columns):
        print(f"  {table}: FORMES DIFFÉRENTES vous {a.shape} / chaîne {b.shape}")
        continue
    diffs = {c: int((a[c].fillna("") != b[c].fillna("")).sum()) for c in a.columns}
    diffs = {c: n for c, n in diffs.items() if n}
    print(f"  {table}: " + ("IDENTIQUE" if not diffs else f"colonnes différentes {diffs}"))

# ---- Contrôles par année ----
print("\n=== USAGERS PAR ANNÉE (après chaîne) ===")
lignes = []
for annee in ANNEES:
    net = (BASE / "data" / "processed" / "_verif_2025" / "nettoye") if annee == 2025 \
        else BASE / "data" / "processed" / str(annee) / "nettoye"
    u = pd.read_csv(net / f"usagers_{annee}.csv", sep=";", dtype="string",
                    encoding="utf-8-sig", low_memory=False)
    lignes.append({"annee": annee, "usagers": len(u), "tues": int((u["grav"] == "2").sum()),
                   "grav_hors_1_a_4": int((~u["grav"].isin(["1", "2", "3", "4"])).sum())})
print(pd.DataFrame(lignes).to_string(index=False))
print("\nÀ comparer à baac_clean.csv : tués 2 780, 3 219, 3 550, 3 398, 3 432, 3 515.")
print("\n=== BILAN ===")
print(bilan.to_string(index=False))
print("\n✅ Terminé. Bilan : data/processed/bilan_chaine_toutes_annees.csv")