import pandas as pd

d = pd.read_csv("data/processed/lieux.csv", sep=";",
                usecols=["num_acc", "annee_fichier", "vma"], dtype=str)
d["v"] = pd.to_numeric(d["vma"], errors="coerce")
d.loc[~d["v"].between(10, 130), "v"] = float("nan")

premiere = (d.drop_duplicates(["annee_fichier", "num_acc"])
              .groupby("annee_fichier")["v"].apply(lambda s: round(s.isna().mean() * 100, 1)))
toutes = (d.groupby(["annee_fichier", "num_acc"])["v"].max().isna()
            .groupby("annee_fichier").mean().mul(100).round(1))
lignes = d.groupby("annee_fichier")["num_acc"].apply(lambda s: round(len(s) / s.nunique(), 2))

print(pd.DataFrame({"lignes_par_accident": lignes,
                    "% manquant, 1ere ligne": premiere,
                    "% manquant, aucune ligne renseignee": toutes}))