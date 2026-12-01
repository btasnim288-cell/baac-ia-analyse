import pandas as pd

P = "data/processed/"
car = pd.read_csv(P + "caracteristiques.csv", sep=";", dtype=str)
usg = pd.read_csv(P + "usagers.csv", sep=";", dtype=str)
lieux = pd.read_csv(P + "lieux.csv", sep=";", dtype=str)

print("\n== lieux : lignes vs accidents uniques ==")
print(lieux.groupby("annee_fichier")["num_acc"].agg(["size", "nunique"]))

print("\n== caracteristiques : lignes vs accidents uniques ==")
print(car.groupby("annee_fichier")["num_acc"].agg(["size", "nunique"]))

print("\n== usagers sans accident correspondant, par année ==")
orphelins = ~usg["num_acc"].isin(car["num_acc"])
print(orphelins.groupby(usg["annee_fichier"]).sum())
print("Total des orphelins :", orphelins.sum())

print("\n== exemples de num_acc ==")
print(car.groupby("annee_fichier")["num_acc"].first())
print(usg.groupby("annee_fichier")["num_acc"].first())

print("\n== valeurs de 'an' ==")
print(car.groupby("annee_fichier")["an"].agg(lambda s: s.value_counts(dropna=False).head(2).to_dict()))

for nom, t in [("car", car), ("usagers", usg), ("lieux", lieux)]:
    brut = t["num_acc"]
    propre = brut.str.replace(r"\s", "", regex=True)
    print(f"\n{nom} | num_acc vides : {brut.isna().sum()}"
          f" | avec espaces : {(brut.notna() & brut.ne(propre)).sum()}")

rep = lieux[lieux.duplicated(["annee_fichier", "num_acc"], keep=False)]
if not rep.empty:
    n = rep.groupby(["annee_fichier", "num_acc"]).nunique(dropna=False)
    print("\n== colonnes qui varient entre les lignes d'un même accident ==")
    print(n.gt(1).sum().sort_values(ascending=False).head(10))
