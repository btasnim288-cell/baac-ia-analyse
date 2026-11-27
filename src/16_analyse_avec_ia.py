"""
Projet BAAC 2025 - Étape 16 : Intégration du SLM Local (Ollama)
Auteurs : Tasnim & Binôme
Objectif : Génération automatique de l'analyse critique des données par IA locale.
"""

from pathlib import Path
import ollama

BASE_DIR = Path(__file__).resolve().parent.parent
DOSSIER_DOCS = BASE_DIR / "docs"
DOSSIER_DOCS.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("ETAPE 16 : INTERROGATION DU SLM LOCAL (OLLAMA)")
print("=" * 70)

# Statistiques réelles issues du nettoyage BAAC 2025
statistiques_baac = """
JEU DE DONNÉES : BAAC France 2025 (Accidents corporels de la circulation)
DONNÉES NETTOYÉES : 126 376 usagers impliqués, 55 093 accidents.

RÉPARTITION DE LA GRAVITÉ :
- Indemnes : 53 277 personnes (42.16 %)
- Blessés légers : 49 983 personnes (39.55 %)
- Blessés hospitalisés : 19 601 personnes (15.51 %)
- Tués : 3 515 personnes (2.78 %)

PROFIL D'ÂGE DES USAGERS :
- Âge moyen : 38.9 ans (Écart-type : 19.4 ans)
- Âge médian : 36 ans
- 25 % des personnes ont 23 ans ou moins (surreprésentation critique des 18-25 ans).
- Les plus âgés atteignent 103 ans.

ÉQUIPEMENTS DE SÉCURITÉ (secu1) :
- Le port de la ceinture et du casque divise massivement le risque de décès.
- Les usagers non équipés subissent une surmortalité très nette.

CONDITIONS MÉTÉOROLOGIQUES (atm) :
- La grande majorité des accidents corporels a lieu par temps normal et en plein jour.
- Toutefois, la mortalité relative est nettement supérieure de nuit sans éclairage public.
"""

prompt = f"""
Tu es un expert data analyst et spécialiste de la sécurité routière.
Voici le bilan statistique issu de notre nettoyage des données BAAC 2025 :

{statistiques_baac}

Consigne :
Rédige une synthèse analytique et critique structurée en 3 points en français :
1. Analyse du bilan humain (mortalité et blessés hospitalisés).
2. Analyse du profil des conducteurs (notamment l'impact de l'âge et de l'expérience).
3. Recommandations concrètes pour les pouvoirs publics basées sur ces chiffres.

Sois précis, professionnel et concis.
"""

print("\nEnvoi des données au modèle local Ollama (llama3.2:3b)...")
print("Veuillez patienter quelques secondes...\n")

try:
    reponse = ollama.chat(
        model='llama3.2:3b',
        messages=[{'role': 'user', 'content': prompt}]
    )
    
    synthese_ia = reponse['message']['content']
    
    print("-" * 70)
    print("RAPPORT RÉDIGÉ PAR L'IA (OLLAMA) :")
    print("-" * 70)
    print(synthese_ia)
    print("-" * 70)
    
    fichier_sortie = DOSSIER_DOCS / "rapport_analyse_ia_ollama.txt"
    with open(fichier_sortie, "w", encoding="utf-8") as f:
        f.write(synthese_ia)
        
    print(f"\n✓ Rapport d'analyse sauvegardé avec succès dans : {fichier_sortie}")

except Exception as e:
    print(f"\n❌ Erreur de connexion à Ollama : {e}")
    print("Vérifiez qu'Ollama est bien lancé.")

print("\n" + "=" * 70)