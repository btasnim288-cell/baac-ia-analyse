"""Génère un notebook VS Code et un rapport HTML autonome : pour chaque figure,
le code (dans le notebook), l'affichage, les RÉSULTATS chiffrés et l'interprétation.

Usage (depuis la racine du projet) :
    python src\\generer_notebook.py
Résultats :
    notebooks\\galerie_figures.ipynb   (à ouvrir dans VS Code)
    docs\\galerie_figures.html         (tous les graphiques + résultats + interprétations dans un seul fichier)
    docs\\resultats_figures.txt        (tous les tableaux, pour les relire ou les envoyer)
Les interprétations sont à écrire dans le dictionnaire INTERPRETATIONS ci-dessous.
"""
import base64
import html
import json
import traceback
from pathlib import Path

import pandas as pd

from galerie_figures import BASE, DOSSIER_FIGURES, lire, scripts_python, trouver_scripts

SORTIE = BASE / "notebooks" / "galerie_figures.ipynb"
SORTIE_HTML = BASE / "docs" / "galerie_figures.html"
SORTIE_TXT = BASE / "docs" / "resultats_figures.txt"
CSV = BASE / "data" / "processed" / "baac_clean.csv"
FENETRE = 20

# Clé = nom de la figure sans ".png". Valeur = interprétation en français.
INTERPRETATIONS = {
    "02_impact_equipement_securite": (
        "Le port d'un équipement protecteur change fortement la gravité. Avec la ceinture (code 1), "
        "58,0 % des usagers sont indemnes et 1,6 % sont tués, contre 7,5 % de tués et seulement 7,4 % "
        "d'indemnes sans équipement (code 0). Le dispositif enfant (code 3) donne aussi de bons résultats "
        "(48,5 % d'indemnes, 1,3 % de tués). À l'inverse, le gilet réfléchissant (code 4) est associé à la "
        "part de tués la plus élevée (11,0 %) et à 37,3 % d'hospitalisés. Attention : ces codes (selon la "
        "codification BAAC, à vérifier dans la documentation) correspondent surtout à des types d'usagers "
        "différents (automobilistes, motards, cyclistes, piétons). Le tableau montre donc une association, "
        "pas l'effet isolé de l'équipement."),
    "05_loi_normale_age_par_annee": (
        "L'âge moyen des usagers est très stable : de 37,9 ans (2021) à 38,9 ans (2024-2025), avec un "
        "écart-type d'environ 19 ans qui augmente légèrement (18,7 en 2020, 19,4 en 2025). L'asymétrie reste "
        "positive et proche de 0,55 chaque année : la distribution est étalée vers les âges élevés. Les six "
        "années ont donc la même forme, qui s'écarte d'une loi normale, avec une légère tendance au "
        "vieillissement des usagers."),
    "05_loi_normale_age_toutes_annees": (
        "Sur 724 943 usagers dont l'âge est connu, l'âge moyen est de 38,6 ans (médiane 35 ans, écart-type "
        "19,05). La moyenne supérieure à la médiane et l'asymétrie positive (0,55) indiquent une "
        "distribution étalée vers les âges élevés. L'aplatissement négatif (-0,37) montre qu'elle est plus "
        "aplatie qu'une loi normale. L'âge ne suit donc pas une loi normale, même si la courbe théorique "
        "en donne une approximation grossière."),
    "08_01_volumes_par_annee": (
        "Le nombre d'accidents passe de 47 744 en 2020 (année du confinement) à 56 518 en 2021, puis se "
        "stabilise entre 54 400 et 55 300 de 2022 à 2025. Les usagers suivent la même évolution (105 295 en "
        "2020, entre 125 000 et 129 000 ensuite). Le nombre de tués est le plus bas en 2020 (2 780) et "
        "culmine en 2022 (3 550), avec 3 515 en 2025. Rapporté au nombre d'accidents, cela donne environ 57 "
        "à 58 tués pour 1 000 accidents en 2020-2021 contre 62 à 64 depuis 2022 (calcul à partir du "
        "tableau) : les accidents sont un peu moins nombreux qu'en 2021, mais plus mortels en moyenne."),
    "08_02_part_graves": (
        "La part d'usagers graves (tués + hospitalisés) est remarquablement stable : entre 17,3 % et 18,6 % "
        "selon les années. Elle est la plus basse en 2021 (17,27 %) et la plus haute en 2020 (18,57 %), puis "
        "reste autour de 18,0 à 18,3 % de 2022 à 2025. L'écart maximal n'est que d'environ 1,3 point : la "
        "gravité moyenne n'a pas changé de façon marquée. Attention, l'échelle de l'axe du graphique peut "
        "accentuer visuellement ces petites variations."),
    "08_03_accidents_par_mois": (
        "Les accidents suivent une saisonnalité nette : creux en janvier-février (environ 3 350 à 4 750 par "
        "mois), hausse au printemps, puis maxima en juin (jusqu'à 5 865 en 2021) et en septembre-octobre "
        "(jusqu'à 5 832 en octobre 2021). Août est un creux relatif (4 121 à 4 590) malgré l'été. L'année "
        "2020 se distingue : effondrement en mars (2 609) et surtout en avril (1 208) lors du confinement, "
        "puis nouveau recul en novembre (3 130). Les courbes de 2022 à 2025 sont très proches, ce qui "
        "confirme une saisonnalité stable."),
    "08_04_graves_par_heure": (
        "La part d'usagers graves dépend fortement de l'heure. Elle est la plus élevée la nuit, entre 1 h "
        "et 5 h : environ 22 à 29 % (jusqu'à 29,4 % à 2 h en 2020), contre seulement 13,7 à 14,7 % à 8 h, "
        "le minimum de la journée. Elle reste entre 15 et 20 % de 9 h à 21 h, puis remonte le soir (environ "
        "19 à 24 % à 22 h et 23 h). Les six années ont la même forme ; les écarts entre années sont plus "
        "irréguliers la nuit, car il y a moins d'accidents à ces heures."),
    "08_05_tues_par_usager": (
        "Les conducteurs représentent la grande majorité des tués : de 1 942 en 2020 à environ 2 500 par an "
        "depuis 2022 (2 496 en 2025), soit environ 70 à 72 % du total. Les passagers (413 à 503 par an) et "
        "les piétons (425 à 545 par an) représentent chacun environ 13 à 16 %. Les piétons atteignent leur "
        "maximum en 2025 (545) et les conducteurs en 2022 (2 510). Le creux de 2020 touche surtout les "
        "conducteurs, ce qui est probablement lié à la baisse du trafic pendant le confinement."),
    "08_07_graves_par_age": (
        "La part d'usagers graves suit une courbe en U selon l'âge. Elle est la plus forte chez les 65 ans "
        "et plus (28,2 à 29,7 %), puis chez les 15-17 ans (24,7 à 27,2 %). Elle est la plus faible chez les "
        "25-44 ans (14,1 à 15,1 %) et chez les 0-14 ans (13,5 à 16,6 %). Les 18-24 ans et les 45-64 ans sont "
        "intermédiaires (environ 17,5 à 18,8 %). Sur la période, la part baisse chez les 0-14 ans (16,6 à "
        "13,9 %) et chez les 15-17 ans (27,0 à 24,7 %). Les causes (fragilité des seniors, usage de "
        "deux-roues chez les adolescents) sont des hypothèses à vérifier avec le type de véhicule."),
    "10_accidents_serie": (
        "La série mensuelle comprend 72 mois (2020-2025). Elle présente une saisonnalité annuelle régulière "
        "(creux en hiver, maxima en juin et en septembre-octobre) et une rupture exceptionnelle au "
        "printemps 2020 (1 208 accidents en avril). Hors 2020, il n'y a pas de tendance forte : le total "
        "annuel passe de 56 518 (2021) à 54 402 (2024), soit -3,7 %, puis remonte de 1,3 % en 2025 "
        "(55 093). Cette saisonnalité demande une modélisation adaptée (SARIMA par exemple)."),
    "10_accidents_acf_pacf": (
        "Statistiques de la série mensuelle (72 mois) : 4 498 accidents par mois en moyenne (écart-type "
        "744), médiane 4 539, la moitié des mois entre 4 106 et 4 927, minimum 1 208 (avril 2020) et "
        "maximum 5 865 (juin 2021). Le point bas de 2020 est une valeur extrême liée au confinement ; il "
        "peut perturber les corrélations. Pour lire l'ACF et la PACF, vérifier si des pics significatifs "
        "apparaissent aux retards 12 et 24 (saisonnalité annuelle) et si la PACF décroît rapidement, ce qui "
        "oriente le choix des ordres du modèle."),
    "10_tues_acf_pacf": (
        "Statistiques des tués par mois (72 mois) : 276 tués en moyenne (écart-type 49), médiane 284,5, la "
        "moitié des mois entre 242 et 311, minimum 109 et maximum 365. La variabilité relative (environ "
        "18 %) est proche de celle des accidents (environ 17 %). Le minimum correspond probablement au "
        "confinement de 2020. Comme pour les accidents, lire l'ACF et la PACF en cherchant des pics aux "
        "retards 12 et 24 pour détecter une saisonnalité annuelle."),
    "10_accidents_prevision_2025": (
        "En 2025, le nombre réel d'accidents varie de 3 503 (février) à 5 281 (juin). Entraîné sur "
        "2020-2024, le modèle reproduit bien la forme saisonnière et, d'après le graphique, les 12 valeurs "
        "réelles restent dans l'intervalle de confiance à 95 %. En revanche, la prévision est inférieure au "
        "réel pour environ 10 mois sur 12, en général de 200 à 500 accidents (lecture du graphique), et "
        "l'intervalle est très large (environ ± 1 000) : le modèle est peu précis. Pour conclure, il faut "
        "calculer l'erreur (MAE ou MAPE) et la comparer à un modèle naïf saisonnier."),
    "11_boxplot_age": (
        "La moitié des usagers a entre 23 et 52 ans (médiane 35 ans, moyenne 38,6 ans), soit un écart "
        "interquartile de 29 ans. La moyenne supérieure à la médiane traduit une asymétrie vers les âges "
        "élevés. Avec cet écart interquartile, la limite haute des valeurs usuelles est d'environ 95 ans : "
        "seuls quelques usagers très âgés (jusqu'à 104 ans) sont signalés comme atypiques, et il n'y en a "
        "aucun du côté des jeunes (la limite basse est négative, le minimum est 0)."),
    "11_violon_age_gravite": (
        "L'âge diffère nettement selon la gravité. Les tués sont les plus âgés (âge moyen 47,2 ans, médiane "
        "45 ans) avec la distribution la plus étalée (quartiles à 27 et 66 ans). Les blessés légers sont les "
        "plus jeunes (moyenne 36,0 ans, médiane 32 ans). Les hospitalisés (moyenne 40,5 ans) et les "
        "indemnes (39,8 ans) sont intermédiaires. Les tués ont donc en moyenne plus de 11 ans de plus que "
        "les blessés légers, ce qui rejoint la plus grande fragilité des usagers âgés observée par tranche "
        "d'âge."),
    "12_stationnarite": (
        "Sur les 72 mois (2020-01 à 2025-12, 0 mois manquant), le test ADF sur la série brute donne "
        "ADF = -4,1142 (p = 0,0009 < 0,05) : il n'y a pas de tendance durable, mais la saisonnalité "
        "annuelle reste marquée. Après différenciation régulière (d=1), l'effet saisonnier persiste "
        "(ADF = -2,8235, p = 0,0550 >= 0,05, H0 non rejetée). En revanche, la différenciation "
        "saisonnière (D=1, s=12) supprime le cycle annuel et rend la série nettement stationnaire "
        "(ADF = -3,8907, p = 0,0021 < 0,05), ce qui justifie l'emploi d'un modèle SARIMA (s=12, D=1)."),
}

# Préparation commune des données (affichée dans la première cellule du notebook).
PREPARATION = '''import pandas as pd

d = pd.read_csv("{chemin}", sep=";", low_memory=False)
d["grav_label"] = d["grav"].astype(int).map(
    {{1: "Indemne", 2: "Tué", 3: "Hospitalisé", 4: "Léger"}}).fillna("Autre")
d["tranche_age"] = pd.cut(d["age"], [-1, 14, 17, 24, 44, 64, 120],
                          labels=["0-14", "15-17", "18-24", "25-44", "45-64", "65+"])
serie = d.groupby(["annee_fichier", "mois"])["num_acc"].nunique()   # accidents par mois'''

# Calcul du tableau de résultats de chaque figure (le tableau doit s'appeler res).
RESULTATS = {
    "08_01_volumes_par_annee":
        'res = d.groupby("annee_fichier").agg(usagers=("num_acc", "size"),\n'
        '                                    accidents=("num_acc", "nunique"),\n'
        '                                    tues=("tue", "sum"))',
    "08_02_part_graves":
        'res = (d.groupby("annee_fichier")["grave"].mean() * 100).round(2).to_frame("part_graves_%")',
    "08_03_accidents_par_mois":
        'res = d.groupby(["mois", "annee_fichier"])["num_acc"].nunique().unstack()',
    "08_04_graves_par_heure":
        'res = (d.groupby(["heure", "annee_fichier"])["grave"].mean() * 100).unstack().round(1)',
    "08_05_tues_par_usager":
        'res = d.groupby(["catu", "annee_fichier"])["tue"].sum().unstack()',
    "08_07_graves_par_age":
        'res = (d.groupby(["tranche_age", "annee_fichier"], observed=True)["grave"].mean() * 100)'
        '.unstack().round(1)',
    "02_impact_equipement_securite":
        'res = (pd.crosstab(d["secu1"], d["grav_label"], normalize="index") * 100).round(1)',
    "05_loi_normale_age_par_annee":
        'res = d.groupby("annee_fichier")["age"].agg(["count", "mean", "std", "skew"]).round(2)',
    "05_loi_normale_age_toutes_annees":
        'res = d["age"].agg(["count", "mean", "std", "skew", "kurt", "min", "median", "max"])'
        '.round(2).to_frame("age")',
    "11_boxplot_age":
        'res = d["age"].describe().round(1).to_frame("age")',
    "11_violon_age_gravite":
        'res = d.groupby("grav_label")["age"].describe().round(1)',
    "10_accidents_serie":
        'res = serie.unstack(0)   # accidents par mois (lignes) et par année (colonnes)',
    "10_accidents_acf_pacf":
        'res = serie.describe().round(1).to_frame("accidents par mois")',
    "10_tues_acf_pacf":
        'res = d.groupby(["annee_fichier", "mois"])["tue"].sum().describe().round(1)'
        '.to_frame("tués par mois")',
    "10_accidents_prevision_2025":
        'res = serie.loc[2025].to_frame("accidents réels 2025")',
    "12_stationnarite":
        'from statsmodels.tsa.stattools import adfuller\n'
        'rows = []\n'
        'for nom, sub in [("Brute", serie), ("Diff (d=1)", serie.diff()), ("Diff saison. (D=1, s=12)", serie.diff(12))]:\n'
        '    r = adfuller(sub.dropna(), autolag="AIC")\n'
        '    rows.append({"Série": nom, "ADF": round(r[0], 4), "p-value": round(r[1], 4),\n'
        '                 "Verdict": "Stationnaire" if r[1] < 0.05 else "Non stationnaire"})\n'
        'res = pd.DataFrame(rows).set_index("Série")',
}


def lignes(texte):
    """Format attendu par le notebook : liste de lignes avec retour à la ligne."""
    morceaux = texte.split("\n")
    return [m + "\n" for m in morceaux[:-1]] + [morceaux[-1]]


def extrait_brut(texte, numero):
    l = texte.splitlines()
    debut, fin = max(0, numero - FENETRE), min(len(l), numero + FENETRE // 4 + 1)
    return "\n".join(l[debut:fin]), debut + 1


def cellule_markdown(texte):
    return {"cell_type": "markdown", "metadata": {}, "source": lignes(texte)}


def cellule_code(source, sorties=None):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "source": lignes(source), "outputs": sorties or []}


def cellule_image(png, chemin_relatif):
    donnees = base64.b64encode(png.read_bytes()).decode("ascii")
    source = ("from IPython.display import Image\n"
              f'Image(filename=r"{chemin_relatif}")')
    sortie = {"output_type": "display_data", "metadata": {},
              "data": {"image/png": donnees, "text/plain": ["<IPython.core.display.Image object>"]}}
    return cellule_code(source, [sortie])


def calculer_resultat(code, espace):
    """Exécute le calcul et retourne le tableau (ou None + message d'erreur)."""
    try:
        exec(code, dict(espace), local := {})
        return local["res"], None
    except Exception:
        return None, traceback.format_exc(limit=1)


def sortie_resultat(res, erreur):
    if erreur:
        return {"output_type": "stream", "name": "stderr", "text": lignes(erreur)}
    return {"output_type": "execute_result", "execution_count": None, "metadata": {},
            "data": {"text/plain": lignes(res.to_string()), "text/html": lignes(res.to_html())}}


def cellules_figure(png, codes, tables, rapport):
    titre = png.stem.replace("_", " ")
    cellules = [cellule_markdown(f"## {titre}\n\n`{png.name}`")]

    sources = trouver_scripts(png.name, codes)
    if sources:
        for chemin, texte, numero in sources:
            bloc, debut = extrait_brut(texte, numero)
            rel = chemin.relative_to(BASE).as_posix()
            cellules.append(cellule_markdown(
                f"**Code de la figure** — `{rel}` (à partir de la ligne {debut})\n\n"
                f"```python\n{bloc}\n```"))
    else:
        cellules.append(cellule_markdown("**Code de la figure** — script producteur non trouvé."))

    rel_image = Path("..") / "docs" / "figures" / png.name
    cellules.append(cellule_image(png, rel_image.as_posix()))

    code = RESULTATS.get(png.stem)
    if code and png.stem in tables:
        res, erreur = tables[png.stem]
        cellules.append(cellule_markdown("**Résultats chiffrés**"))
        cellules.append(cellule_code(code + "\nres", [sortie_resultat(res, erreur)]))
        rapport.append(f"===== {png.stem} =====\n{erreur if erreur else res.to_string()}\n")
    else:
        cellules.append(cellule_markdown("**Résultats chiffrés** — pas de tableau automatique "
                                         "pour cette figure (voir le script)."))

    interpretation = INTERPRETATIONS.get(png.stem, "_Interprétation à compléter._")
    cellules.append(cellule_markdown(f"**Interprétation** : {interpretation}"))
    return cellules


def generer_html(pngs, tables):
    """Génère un fichier HTML autonome avec tous les graphiques, tableaux et interprétations."""
    blocs = []
    for png in pngs:
        titre = html.escape(png.stem.replace("_", " "))
        img_b64 = base64.b64encode(png.read_bytes()).decode("ascii")

        tableau_html = ""
        if png.stem in tables:
            res, erreur = tables[png.stem]
            if erreur:
                tableau_html = f'<div class="tableau-wrap"><pre>{html.escape(erreur)}</pre></div>'
            else:
                tableau_html = f'<div class="tableau-wrap">{res.to_html(classes="tableau")}</div>'

        interp = html.escape(INTERPRETATIONS.get(png.stem, "Interprétation à compléter."))
        blocs.append(
            f'<section class="figure-bloc">\n'
            f'  <h2>{titre}</h2>\n'
            f'  <p class="fichier">{html.escape(png.name)}</p>\n'
            f'  <img src="data:image/png;base64,{img_b64}" alt="{titre}">\n'
            f'  {tableau_html}\n'
            f'  <div class="interpretation"><strong>Interprétation :</strong> {interp}</div>\n'
            f'</section>'
        )

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Galerie des figures BAAC 2020-2025</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 1000px; margin: 30px auto; padding: 0 20px; color: #222; }}
  h1 {{ border-bottom: 2px solid #333; padding-bottom: 8px; }}
  .figure-bloc {{ margin: 36px 0; padding-bottom: 24px; border-bottom: 1px solid #ddd; page-break-inside: avoid; }}
  .fichier {{ color: #666; font-family: monospace; font-size: 0.9em; margin-top: -8px; }}
  img {{ max-width: 100%; height: auto; display: block; margin: 12px 0; }}
  .tableau-wrap {{ overflow-x: auto; margin: 12px 0; }}
  table.tableau {{ border-collapse: collapse; font-size: 0.9em; }}
  table.tableau th, table.tableau td {{ border: 1px solid #ccc; padding: 4px 8px; text-align: right; }}
  table.tableau th {{ background: #f4f4f4; }}
  .interpretation {{ background: #f8f9fa; border-left: 4px solid #2b6cb0; padding: 10px 14px; line-height: 1.5; }}
</style>
</head>
<body>
  <h1>Galerie des figures BAAC 2020-2025</h1>
  {"".join(blocs)}
</body>
</html>"""
    SORTIE_HTML.parent.mkdir(exist_ok=True)
    SORTIE_HTML.write_text(page, encoding="utf-8")
    print(f"HTML : {SORTIE_HTML}")


def charger_donnees():
    if not CSV.exists():
        print(f"Attention : {CSV} introuvable, pas de tableaux de résultats.")
        return None
    espace = {}
    exec(PREPARATION.format(chemin=CSV.as_posix()), espace)
    return espace


def main():
    pngs = sorted(DOSSIER_FIGURES.glob("*.png"))
    if not pngs:
        raise SystemExit(f"Aucune figure dans {DOSSIER_FIGURES}")
    codes = {p: lire(p) for p in scripts_python()}
    espace = charger_donnees()
    tables = {}
    if espace is not None:
        for png in pngs:
            code = RESULTATS.get(png.stem)
            if code:
                tables[png.stem] = calculer_resultat(code, espace)
    rapport = []

    cellules = [cellule_markdown("# Galerie des figures BAAC 2020-2025\n\n"
                                 "Pour chaque figure : le code, l'affichage, les résultats chiffrés "
                                 "et l'interprétation."),
                cellule_code(PREPARATION.format(chemin="../data/processed/baac_clean.csv"))]
    for png in pngs:
        cellules.extend(cellules_figure(png, codes, tables, rapport))

    notebook = {"cells": cellules,
                "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python",
                                            "name": "python3"},
                             "language_info": {"name": "python"}},
                "nbformat": 4, "nbformat_minor": 4}
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
    generer_html(pngs, tables)
    if rapport:
        SORTIE_TXT.write_text("\n".join(rapport), encoding="utf-8")
        print(f"Tableaux : {SORTIE_TXT}")
    sans = [p.name for p in pngs if not trouver_scripts(p.name, codes)]
    print(f"{len(pngs)} figures -> {SORTIE}")
    if sans:
        print("Sans script trouvé :", ", ".join(sans))


if __name__ == "__main__":
    main()