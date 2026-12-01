"""
Contrôle que le nettoyage a bien été fait (2020-2025)
Compare les données brutes et nettoyées, et teste l'absence de valeurs aberrantes.
"""
import time
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN = BASE_DIR / "data" / "processed" / "baac_clean.csv"
JOURNAL = BASE_DIR / "data" / "processed" / "journal_nettoyage.csv"
ANNEES = range(2020, 2026)

resultats = []


def test(nom, ok, detail=""):
    resultats.append(ok)
    print(f"  [{'OK' if ok else 'ÉCHEC'}] {nom} {detail}")


print("1. Fichiers produits")
for f in (CLEAN, JOURNAL):
    existe = f.exists()
    quand = time.strftime("%d/%m/%Y %H:%M", time.localtime(f.stat().st_mtime)) if existe else "absent"
    test(f.name, existe, f"(modifié le {quand})")

if not CLEAN.exists():
    raise SystemExit("baac_clean.csv absent : lancez d'abord les scripts 03b puis 03c.")

d = pd.read_csv(CLEAN, sep=";", low_memory=False)

print("\n2. Brut -> nettoyé (usagers)")
total_brut = 0
for a in ANNEES:
    f = BASE_DIR / "data" / "raw" / str(a) / f"usagers_{a}.csv"
    if f.exists():
        total_brut += len(pd.read_csv(f, sep=";", usecols=[0], dtype=str))
print(f"  usagers bruts : {total_brut:,} | usagers nettoyés : {len(d):,} | "
      f"supprimés : {total_brut - len(d):,}")
test("des lignes sans gravité valide ont été retirées", 0 < total_brut - len(d) < 5000)

print("\n3. Valeurs aberrantes absentes")
test("gravité uniquement 1 à 4", d["grav"].isin([1, 2, 3, 4]).all())
test("âge entre 0 et 105 ans", d["age"].dropna().between(0, 105).all(),
     f"(min {d['age'].min():.0f}, max {d['age'].max():.0f})")
test("vitesse autorisée entre 10 et 130", d["vma"].dropna().between(10, 130).all(),
     f"(min {d['vma'].min():.0f}, max {d['vma'].max():.0f})")
test("nombre de voies entre 0 et 12", d["nbv"].dropna().between(0, 12).all())
test("heure entre 0 et 23", d["heure"].dropna().between(0, 23).all())
metro = d[d["metropole"] == 1]
test("GPS métropole dans la France", (metro["lat"].dropna().between(41, 52).all()
                                      and metro["long"].dropna().between(-6, 10).all()))

print("\n4. Codes -1 (« non renseigné ») remplacés par des manquants")
cols = [c for c in d.select_dtypes("number").columns if c not in ("lat", "long")]
restes = {c: int((d[c] == -1).sum()) for c in cols if (d[c] == -1).any()}
test("plus aucun code -1", not restes, f"({restes})" if restes else "")

print("\n5. Cohérence entre années")
par = d.groupby("annee_fichier").agg(usagers=("num_acc", "size"), tues=("tue", "sum"),
                                     part_graves=("grave", "mean")).round(3)
print(par.to_string())
test("6 années présentes", d["annee_fichier"].nunique() == 6)
test("part de graves stable (entre 15 % et 20 %)", par["part_graves"].between(0.15, 0.20).all())

print("\n6. Journal de nettoyage")
if JOURNAL.exists():
    j = pd.read_csv(JOURNAL, sep=";")
    print(f"  codes -1 vidés : {int(j['codes_moins_un_vides'].sum()):,}")
    print(f"  doublons supprimés : {int(j['doublons_supprimes'].sum())}")
    print(f"  usagers sans gravité valide retirés : {int(j['grav_invalide_supprimes'].sum())}")
    print(f"  vitesses aberrantes vidées : {int(j['vma_aberrantes_videes'].sum())}")

print(f"\nBILAN : {sum(resultats)}/{len(resultats)} contrôles réussis")