"""Génère UN SEUL fichier HTML : chaque figure de docs/figures avec le code qui l'a produite.

Usage (depuis la racine du projet) :
    python src\\galerie_figures.py
Résultat : docs\\galerie_figures.html (images incluses, s'ouvre dans le navigateur).
"""
import base64
import html
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DOSSIER_FIGURES = BASE / "docs" / "figures"
SORTIE = BASE / "docs" / "galerie_figures.html"
FENETRE = 20  # lignes de code affichées avant/après l'endroit où la figure est enregistrée


def lire(chemin):
    return chemin.read_text(encoding="utf-8", errors="replace")


def scripts_python():
    """Tous les .py du projet (src/ et racine), sans ce script."""
    trouves = list(BASE.glob("*.py")) + list((BASE / "src").glob("*.py"))
    return [p for p in trouves if p.resolve() != Path(__file__).resolve()]


def candidats_motifs(nom_png):
    """Nom exact d'abord, puis préfixes plus courts (si le nom est construit avec une variable)."""
    stem = Path(nom_png).stem
    motifs = [nom_png, stem]
    morceaux = stem.split("_")
    while len(morceaux) > 2:
        morceaux = morceaux[:-1]
        prefixe = "_".join(morceaux)
        if len(prefixe) >= 12:
            motifs.append(prefixe)
    return motifs


def motifs_variables(nom_png):
    """Motifs pour les noms construits avec une variable : 10_{cle}_serie.png
    reconnu pour 10_accidents_serie.png ou 10_tues_serie.png."""
    morceaux = Path(nom_png).stem.split("_")
    motifs = []
    for i in range(1, len(morceaux)):
        avant = "_".join(morceaux[:i])
        apres = "_".join(morceaux[i + 1:])
        motifs.append(re.escape(avant + "_") + r"\{[^}]*\}"
                      + (re.escape("_" + apres) if apres else ""))
    return motifs


def trouver_scripts(nom_png, codes):
    """Retourne [(chemin, texte, numéro de ligne)] des scripts qui mentionnent la figure."""
    exacts = candidats_motifs(nom_png)[:2]
    recherches = ([(m, False) for m in exacts]
                  + [(m, True) for m in motifs_variables(nom_png)]
                  + [(m, False) for m in candidats_motifs(nom_png)[2:]])
    for motif, est_regex in recherches:
        res = []
        for chemin, texte in codes.items():
            for i, ligne in enumerate(texte.splitlines()):
                if (re.search(motif, ligne) if est_regex else motif in ligne):
                    res.append((chemin, texte, i))
                    break
        if res:
            return res
    return []


def extrait(texte, numero):
    lignes = texte.splitlines()
    debut, fin = max(0, numero - FENETRE), min(len(lignes), numero + FENETRE // 4 + 1)
    return "\n".join(f"{i + 1:4d}  {lignes[i]}" for i in range(debut, fin))


def image_base64(chemin):
    return base64.b64encode(chemin.read_bytes()).decode("ascii")


def bloc_figure(png, codes):
    titre = png.stem.replace("_", " ")
    morceaux = [f'<section id="{html.escape(png.stem)}"><h2>{html.escape(titre)}</h2>',
                f'<p class="fichier">{html.escape(png.name)}</p>',
                f'<img src="data:image/png;base64,{image_base64(png)}" alt="{html.escape(titre)}">']
    sources = trouver_scripts(png.name, codes)
    if not sources:
        morceaux.append("<p class='absent'>Script producteur non trouvé "
                        "(le nom de la figure n'apparaît dans aucun script).</p>")
    for chemin, texte, numero in sources:
        rel = chemin.relative_to(BASE)
        morceaux.append(f"<h3>Code : {html.escape(str(rel))} (ligne {numero + 1})</h3>")
        morceaux.append(f"<pre><code>{html.escape(extrait(texte, numero))}</code></pre>")
        morceaux.append(f"<details><summary>Voir le script complet</summary>"
                        f"<pre><code>{html.escape(texte)}</code></pre></details>")
    morceaux.append("</section>")
    return "\n".join(morceaux)


CSS = """
body{font-family:Segoe UI,Arial,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#222}
h1{border-bottom:3px solid #c0392b;padding-bottom:.4rem}
section{margin:2.5rem 0;padding-bottom:1.5rem;border-bottom:1px solid #ddd}
img{max-width:100%;border:1px solid #ddd;border-radius:6px}
pre{background:#1e1e1e;color:#d4d4d4;padding:1rem;overflow:auto;border-radius:6px;font-size:13px}
.fichier{color:#888;font-size:.85rem;margin:0}
.absent{color:#c0392b}
summary{cursor:pointer;color:#2c6fbb;margin:.5rem 0}
nav a{display:inline-block;margin:.15rem .6rem .15rem 0;font-size:.9rem}
"""


def main():
    pngs = sorted(DOSSIER_FIGURES.glob("*.png"))
    if not pngs:
        raise SystemExit(f"Aucune figure dans {DOSSIER_FIGURES}")
    codes = {p: lire(p) for p in scripts_python()}

    sommaire = " ".join(f'<a href="#{html.escape(p.stem)}">{html.escape(p.stem)}</a>' for p in pngs)
    corps = "\n".join(bloc_figure(p, codes) for p in pngs)
    page = (f"<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
            f"<title>Galerie des figures BAAC</title><style>{CSS}</style></head><body>"
            f"<h1>Galerie des figures BAAC 2020-2025</h1><nav>{sommaire}</nav>{corps}</body></html>")
    SORTIE.write_text(page, encoding="utf-8")

    sans_code = [p.name for p in pngs if not trouver_scripts(p.name, codes)]
    print(f"{len(pngs)} figures -> {SORTIE}")
    if sans_code:
        print("Sans script trouvé :", ", ".join(sans_code))


if __name__ == "__main__":
    main()