"""Agent IA pour BAAC : Ollama comprend la question, Python calcule, Plotly trace."""
import json
import re

import ollama
import pandas as pd
import plotly.express as px

MODELE = "llama3.2:3b"   # essayez "llama3.1:8b" si votre RAM le permet

LABELS_GRAV = {1: "Indemne", 2: "Tué", 3: "Hospitalisé", 4: "Léger"}

DIMENSIONS = {
    "annee_fichier": "année",
    "mois": "mois",
    "heure": "heure de la journée",
    "grav_label": "gravité (Indemne, Léger, Hospitalisé, Tué)",
    "tranche_age": "tranche d'âge",
    "lum": "luminosité",
    "atm": "conditions atmosphériques",
    "catu": "catégorie d'usager",
    "catv": "catégorie de véhicule",
    "secu1": "équipement de sécurité",
    "jour_semaine": "jour de la semaine",
    "weekend": "week-end ou semaine",
    "sexe": "sexe",
    "trajet": "motif du trajet",
    "dep": "département",
    "catr": "type de route",
    "agg": "agglomération",
    "int": "type d'intersection",
    "surf": "état de la surface",
    "col": "type de collision",
    "vma": "vitesse maximale autorisée",
    "place": "place dans le véhicule",
}
METRIQUES = {
    "usagers": "nombre d'usagers",
    "tues": "nombre de tués",
    "graves": "nombre d'usagers graves (tués + hospitalisés)",
    "part_graves": "part d'usagers graves en %",
    "age_moyen": "âge moyen",
    "accidents": "nombre d'accidents",
    "part_tues": "part d'usagers tués en %",
}


def preparer(df):
    """Ajoute les colonnes dérivées (à appeler une seule fois, puis mettre en cache)."""
    d = df.copy()
    d["grav_label"] = d["grav"].astype(int).map(LABELS_GRAV).fillna("Autre")
    d["tranche_age"] = pd.cut(
        d["age"], [-1, 14, 17, 24, 44, 64, 120],
        labels=["0-14", "15-17", "18-24", "25-44", "45-64", "65+"])
    return d


def comprendre(question):
    prompt = (
        "Tu transformes une question sur des accidents de la route en JSON.\n"
        f"Métriques possibles : {list(METRIQUES)}\n"
        f"Regroupements possibles (par, color) : {list(DIMENSIONS)}\n"
        "Graphiques possibles : bar, line, pie.\n"
        'Format : {"metrique": "...", "par": "...", "color": null ou un regroupement, '
        '"graphique": "bar|line|pie", "top": null ou un entier}\n'
        'Les années citées et « en N phrases » sont gérées ailleurs : ignore-les. '
        'Si aucune métrique n\'est précisée, utilise "usagers".\n'
        'Si la question est impossible avec ces colonnes, réponds {"erreur": "raison courte"}.\n\n'
        "Exemples :\n"
        'Q: Quelle année a eu le plus de tués ?\n'
        'R: {"metrique":"tues","par":"annee_fichier","color":null,"graphique":"bar","top":null}\n'
        'Q: Répartition de la gravité\n'
        'R: {"metrique":"usagers","par":"grav_label","color":null,"graphique":"pie","top":null}\n'
        'Q: Part de graves selon l\'heure\n'
        'R: {"metrique":"part_graves","par":"heure","color":null,"graphique":"line","top":null}\n'
        'Q: Usagers par tranche d\'âge et par gravité\n'
        'R: {"metrique":"usagers","par":"tranche_age","color":"grav_label","graphique":"bar","top":null}\n'
        'Q: Quels sont les 5 types de véhicules les plus impliqués ?\n'
        'R: {"metrique":"usagers","par":"catv","color":null,"graphique":"bar","top":5}\n'
        'Q: Compare les tués en 2021 et 2024\n'
        'R: {"metrique":"tues","par":"annee_fichier","color":null,"graphique":"bar","top":null}\n'
        'Q: Compare 2021 et 2024 en 3 phrases\n'
        'R: {"metrique":"usagers","par":"annee_fichier","color":null,"graphique":"bar","top":null}\n'
        'Q: Évolution des tués par mois en 2023\n'
        'R: {"metrique":"tues","par":"mois","color":null,"graphique":"line","top":null}\n'
        'Q: Nombre d\'accidents par département\n'
        'R: {"metrique":"accidents","par":"dep","color":null,"graphique":"bar","top":10}\n'
        'Q: Part de tués selon le type de route\n'
        'R: {"metrique":"part_tues","par":"catr","color":null,"graphique":"bar","top":null}\n\n'
        f"Q: {question}\nR:"
    )
    rep = ollama.chat(model=MODELE, format="json",
                      messages=[{"role": "user", "content": prompt}],
                      options={"temperature": 0})
    spec = json.loads(rep["message"]["content"])

    if "erreur" in spec:
        raise ValueError("Question non prise en charge : " + str(spec["erreur"]))
    if spec.get("metrique") not in METRIQUES:
        raise ValueError("Je n'ai pas compris ce qu'il faut mesurer. "
                         f"Métriques possibles : {', '.join(METRIQUES)}.")
    if spec.get("par") not in DIMENSIONS:
        raise ValueError("Je n'ai pas compris le regroupement demandé. "
                         f"Possibles : {', '.join(DIMENSIONS)}.")
    if spec.get("color") not in DIMENSIONS or spec.get("color") == spec["par"]:
        spec["color"] = None
    top = spec.get("top")
    spec["top"] = int(top) if isinstance(top, (int, float)) and 0 < top <= 50 else None
    return spec


def type_graphique(question, spec):
    """Les mots de l'utilisateur ont priorité sur le choix du modèle."""
    q = question.lower()
    if "camembert" in q or "répartition" in q or "repartition" in q:
        return "pie"
    if any(m in q for m in ("courbe", "évolution", "evolution", "tendance")):
        return "line"
    if "barre" in q or "histogramme" in q:
        return "bar"
    return spec.get("graphique") if spec.get("graphique") in ("bar", "line", "pie") else "bar"


def calculer(df, spec):
    cols = [spec["par"]] + ([spec["color"]] if spec["color"] else [])
    d = df.dropna(subset=cols)
    g = d.groupby(cols, observed=True)
    m = spec["metrique"]
    if m == "usagers":
        t = g.size()
    elif m == "tues":
        t = g["tue"].sum()
    elif m == "graves":
        t = g["grave"].sum()
    elif m == "part_graves":
        t = g["grave"].mean() * 100
    elif m == "accidents":
        t = g["num_acc"].nunique()
    elif m == "part_tues":
        t = g["tue"].mean() * 100
    else:
        t = g["age"].mean()
    t = t.round(2).reset_index(name=m)
    if spec["top"]:
        t = t.sort_values(m, ascending=False).head(spec["top"])
    return t


def dessiner(t, spec, genre, titre):
    par, m, c = spec["par"], spec["metrique"], spec["color"]
    if genre == "pie":
        return px.pie(t, names=par, values=m, hole=0.4, title=titre)
    if genre == "line":
        fig = px.line(t, x=par, y=m, color=c, markers=True, title=titre)
    else:
        fig = px.bar(t, x=par, y=m, color=c, barmode="group", title=titre)
    fig.update_xaxes(type="category")
    return fig


def repondre(question, df_complet, annees_defaut):
    """df_complet : sortie de preparer(). annees_defaut : années de la barre latérale."""
    spec = comprendre(question)

    annees = [int(a) for a in re.findall(r"\b202[0-5]\b", question)] or list(annees_defaut)
    df = df_complet[df_complet["annee_fichier"].isin(annees)]
    if df.empty:
        raise ValueError("Aucune donnée pour les années demandées.")

    t = calculer(df, spec)
    genre = type_graphique(question, spec)
    periode = str(annees[0]) if len(annees) == 1 else f"{min(annees)}-{max(annees)}"
    titre = f"{METRIQUES[spec['metrique']].capitalize()} par {DIMENSIONS[spec['par']]} ({periode})"
    fig = dessiner(t, spec, genre, titre)

    m, par = spec["metrique"], spec["par"]
    repere = ""
    if len(t) > 1 and not spec["color"]:
        haut, bas = t.loc[t[m].idxmax()], t.loc[t[m].idxmin()]
        repere = (f"**Maximum : {haut[par]} ({haut[m]:,.2f}) · "
                  f"Minimum : {bas[par]} ({bas[m]:,.2f})**")

    try:
        rep = ollama.chat(
            model=MODELE,
            messages=[{"role": "user", "content": (
                f"Question : {question}\n\nTableau exact ({titre}) :\n"
                f"{t.head(40).to_string(index=False)}\n\n"
                "Réponds en français en 3 phrases maximum, sans code. "
                "Utilise uniquement les chiffres du tableau, n'invente aucune cause.")}],
            options={"temperature": 0})
        commentaire = rep["message"]["content"]
    except Exception:
        commentaire = ""

    texte = "\n\n".join(x for x in (repere, commentaire) if x) or "Voir le tableau."
    return {"spec": spec, "table": t, "fig": fig, "texte": texte}