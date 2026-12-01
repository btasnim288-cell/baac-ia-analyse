"""
Commentaire des résultats BAAC avec Ollama : faits calculés en Python,
le modèle ne fait que reformuler.
"""
import requests
import pandas as pd
from pathlib import Path

MODELE = "llama3.2:3b"
URL = "http://localhost:11434/api/chat"

BASE_DIR = Path(__file__).resolve().parent.parent
resume = pd.read_csv(BASE_DIR / "data" / "processed" / "resume_par_annee.csv", sep=";")
resume = resume.rename(columns={"annee_fichier": "annee"}).set_index("annee")
imp = pd.read_csv(BASE_DIR / "data" / "processed" / "importance_variables.csv",
                  sep=";").head(8)

DEFS = {"secu1": "équipement de sécurité de l'usager (ceinture, casque...)",
        "secu2": "second équipement de sécurité", "catv": "catégorie de véhicule",
        "obsm": "obstacle mobile heurté", "obs": "obstacle fixe heurté",
        "age": "âge de l'usager", "col": "type de collision",
        "vma": "vitesse maximale autorisée", "manv": "manœuvre avant l'accident",
        "place": "place occupée dans le véhicule", "sexe": "sexe de l'usager",
        "choc": "point de choc initial"}


def var(a, b):
    return (resume.loc[b] - resume.loc[a]) / resume.loc[a] * 100


a = var(2020, 2025)["accidents"]; a1 = var(2020, 2021)["accidents"]
a2 = var(2021, 2024)["accidents"]; t = var(2020, 2025)["tues"]

faits = ["Chiffres par année :"]
for an, r in resume.iterrows():
    faits.append(f"- {an} : {int(r.accidents)} accidents, {int(r.tues)} tués, "
                 f"{r.part_graves * 100:.1f} % d'usagers graves")
faits += [f"Accidents : {a1:+.1f} % de 2020 à 2021, {a2:+.1f} % de 2021 à 2024, "
          f"{a:+.1f} % de 2020 à 2025.",
          f"Tués : {t:+.1f} % de 2020 à 2025."]
variables = [f"{i}. {r.variable} = {DEFS.get(r.variable, r.variable)}"
             for i, r in enumerate(imp.itertuples(), 1)]

prompt = f"""Rédige en français 3 courts paragraphes à partir de ces faits sur les accidents
corporels en France (BAAC 2020-2025). Utilise uniquement ces chiffres, tels quels.
N'invente aucun chiffre ni aucune cause. Précise que 2020 est une année atypique
(confinements liés au Covid). N'écris aucune explication sur les causes des variations.

{chr(10).join(faits)}

Paragraphe 1 : évolution des accidents et des tués.
Paragraphe 2 : variables les plus associées à la gravité, dans cet ordre exact :
{chr(10).join(variables)}
Paragraphe 3 : limites (analyse descriptive, associations et non causalité)."""

try:
    r = requests.post(URL, json={"model": MODELE, "stream": False,
                                 "messages": [{"role": "user", "content": prompt}],
                                 "options": {"temperature": 0.1}}, timeout=600)
    r.raise_for_status()
    texte = r.json()["message"]["content"]
except Exception as e:
    raise SystemExit(f"Erreur : {e}")

sortie = BASE_DIR / "docs" / "analyse_ollama.md"
sortie.parent.mkdir(exist_ok=True)
sortie.write_text(texte, encoding="utf-8")
print(texte)
print("\n--- Faits fournis au modèle (à comparer au texte) ---")
print("\n".join(faits))