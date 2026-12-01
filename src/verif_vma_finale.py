import pandas as pd

d = pd.read_csv("data/processed/baac_clean.csv", sep=";",
                usecols=["num_acc", "annee_fichier", "vma"], low_memory=False)
d = d.drop_duplicates("num_acc")
print((d.groupby("annee_fichier")["vma"].apply(lambda s: round(s.isna().mean() * 100, 1))))