"""
Téléchargement automatique des données BAAC de 2020 à 2024 depuis data.gouv.fr
"""
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Liens officiels stables data.gouv.fr pour chaque année
URLS_BAAC = {
    2020: {
        "caracteristiques": "https://www.data.gouv.fr/fr/datasets/r/9fcbfa0a-3c0b-449d-a41a-81f31929310e",
        "lieux": "https://www.data.gouv.fr/fr/datasets/r/864377fb-3575-4089-a292-1c25f4961b78",
        "vehicules": "https://www.data.gouv.fr/fr/datasets/r/fc47c617-66a7-4712-ba7d-cb885c276f5f",
        "usagers": "https://www.data.gouv.fr/fr/datasets/r/ee654131-482f-48e0-a4a5-9a8427f677b1"
    },
    2021: {
        "caracteristiques": "https://www.data.gouv.fr/fr/datasets/r/86588f61-2675-45cf-8bb6-1f95a4993a46",
        "lieux": "https://www.data.gouv.fr/fr/datasets/r/a6ec42bb-d956-427c-9e2e-2fb7d4a57049",
        "vehicules": "https://www.data.gouv.fr/fr/datasets/r/a3c61c32-e806-4448-b4b6-eb102e1c3a64",
        "usagers": "https://www.data.gouv.fr/fr/datasets/r/baa3c706-e75a-43c3-b924-a169b4e6a0d2"
    },
    2022: {
        "caracteristiques": "https://www.data.gouv.fr/fr/datasets/r/5fc299c0-e5d4-4e0b-93ff-d961689dd2b6",
        "lieux": "https://www.data.gouv.fr/fr/datasets/r/35091a13-4395-460b-8012-d96e5797379f",
        "vehicules": "https://www.data.gouv.fr/fr/datasets/r/0df21f73-6101-4475-8eb4-d835ea39439a",
        "usagers": "https://www.data.gouv.fr/fr/datasets/r/688ec3dd-7f9f-431d-b8d9-2eb943615eb4"
    },
    2023: {
        "caracteristiques": "https://www.data.gouv.fr/fr/datasets/r/45f94d99-0e86-449e-b873-199b0c0f9976",
        "lieux": "https://www.data.gouv.fr/fr/datasets/r/d4399e57-a3f2-4467-bc5f-863a1cc00e39",
        "vehicules": "https://www.data.gouv.fr/fr/datasets/r/52ea2b0d-13fa-4d1a-be06-be51e8471a9d",
        "usagers": "https://www.data.gouv.fr/fr/datasets/r/7cf7a8f9-4b6e-4402-9907-2a5a54483e5a"
    },
    2024: {
        "caracteristiques": "https://www.data.gouv.fr/fr/datasets/r/d5e86d7d-24e5-4f36-b601-5743b17c1822",
        "lieux": "https://www.data.gouv.fr/fr/datasets/r/6f8846c2-b5e1-4c74-be47-75e13d985a54",
        "vehicules": "https://www.data.gouv.fr/fr/datasets/r/6a4d8c82-e325-4a6f-b271-f9ea3f58e382",
        "usagers": "https://www.data.gouv.fr/fr/datasets/r/33ef3a31-7b98-4d54-a63e-b83d1c42f36d"
    }
}

for annee, tables in URLS_BAAC.items():
    dossier = BASE_DIR / "data" / "raw" / str(annee)
    dossier.mkdir(parents=True, exist_ok=True)
    print(f"\n Téléchargement de l'année {annee}...")
    
    for table_nom, url in tables.items():
        fichier_dest = dossier / f"{table_nom}_{annee}.csv"
        if not fichier_dest.exists():
            print(f"  -> Téléchargement de {table_nom}_{annee}.csv...")
            try:
                r = requests.get(url, allow_redirects=True, timeout=60)
                if r.status_code == 200:
                    with open(fichier_dest, "wb") as f:
                        f.write(r.content)
                    print(f"     ✓ {table_nom}_{annee}.csv sauvegardé ({len(r.content)//1024} Ko)")
                else:
                    print(f"     ❌ Erreur HTTP {r.status_code}")
            except Exception as e:
                print(f"     ❌ Erreur : {e}")
        else:
            print(f"  ✓ {table_nom}_{annee}.csv existe déjà.")

print("\n" + "=" * 60)
print("TOUS LES TÉLÉCHARGEMENTS SONT TERMINÉS !")
print("=" * 60)
