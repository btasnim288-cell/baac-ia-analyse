import pandas as pd

for t in ["caracteristiques", "lieux", "usagers", "vehicules"]:
    a = pd.read_csv(f"data/processed/2025/types/{t}_2025_types.csv", sep=";", dtype=str)
    b = pd.read_csv(f"data/processed/2025/types_multi/{t}_2025_types.csv", sep=";", dtype=str)
    print(f"\n=== {t}")
    print("lignes  vous / moi :", len(a), len(b))
    print("colonnes seulement chez vous :", sorted(set(a.columns) - set(b.columns)))
    print("colonnes seulement chez moi  :", sorted(set(b.columns) - set(a.columns)))
    if len(a) == len(b):
        communes = [c for c in a.columns if c in b.columns]
        diff = {c: int((a[c].fillna("") != b[c].fillna("")).sum()) for c in communes}
        diff = {c: n for c, n in diff.items() if n > 0}
        print("colonnes avec des valeurs différentes :", diff or "aucune")
        for c in list(diff)[:3]:
            m = a[c].fillna("") != b[c].fillna("")
            print("  exemple", c, "(vous, moi) :",
                  list(zip(a.loc[m, c].head(3), b.loc[m, c].head(3))))

u20 = pd.read_csv("data/processed/2020/types_multi/usagers_2020_types.csv", sep=";", nrows=1).columns
u21 = pd.read_csv("data/processed/2021/types_multi/usagers_2021_types.csv", sep=";", nrows=1).columns
print("\nColonnes d'usagers présentes en 2021 mais pas en 2020 :", sorted(set(u21) - set(u20)))