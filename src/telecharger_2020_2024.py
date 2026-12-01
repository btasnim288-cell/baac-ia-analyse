"""
TÃ©lÃ©chargement des donnÃ©es BAAC 2020-2024 depuis data.gouv.fr
(URLs rÃ©elles relevÃ©es via l'API du jeu de donnÃ©es)
"""
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RACINE = ("https://static.data.gouv.fr/resources/"
          "bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere-annees-de-")

URLS_BAAC = {
    2020: {
        "caracteristiques": RACINE + "2005-a-2019/20211110-111202/caracteristiques-2020.csv",
        "lieux":            RACINE + "2005-a-2019/20211110-111603/lieux-2020.csv",
        "vehicules":        RACINE + "2005-a-2019/20211110-111722/vehicules-2020.csv",
        "usagers":          RACINE + "2005-a-2019/20211110-111817/usagers-2020.csv",
    },
    2021: {
        "caracteristiques": RACINE + "2005-a-2020/20221024-113743/carcteristiques-2021.csv",
        "lieux":            RACINE + "2005-a-2020/20221024-113901/lieux-2021.csv",
        "vehicules":        RACINE + "2005-a-2020/20221024-113925/vehicules-2021.csv",
        "usagers":          RACINE + "2005-a-2022/20231009-140337/usagers-2021.csv",
    },
    2022: {
        "caracteristiques": RACINE + "2005-a-2021/20231005-093927/carcteristiques-2022.csv",
        "lieux":            RACINE + "2005-a-2021/20231005-094112/lieux-2022.csv",
        "vehicules":        RACINE + "2005-a-2021/20231005-094147/vehicules-2022.csv",
        "usagers":          RACINE + "2005-a-2021/20231005-094229/usagers-2022.csv",
    },
    2023: {
        "caracteristiques": RACINE + "2005-a-2023/20241028-103125/caract-2023.csv",
        "lieux":            RACINE + "2005-a-2023/20241023-153219/lieux-2023.csv",
        "vehicules":        RACINE + "2005-a-2023/20241023-153253/vehicules-2023.csv",
        "usagers":          RACINE + "2005-a-2023/20241023-153328/usagers-2023.csv",
    },
    2024: {
        "caracteristiques": RACINE + "2005-a-2024/20251021-115900/caract-2024.csv",
        "lieux":            RACINE + "2005-a-2024/20251021-115812/lieux-2024.csv",
        "vehicules":        RACINE + "2005-a-2024/20251107-100240/vehicules-2024.csv",
        "usagers":          RACINE + "2005-a-2024/20251021-115506/usagers-2024.csv",
    },
}

for annee, tables in URLS_BAAC.items():
    dossier = BASE_DIR / "data" / "raw" / str(annee)
    dossier.mkdir(parents=True, exist_ok=True)
    print(f"\n AnnÃ©e {annee}")

    for table, url in tables.items():
        dest = dossier / f"{table}_{annee}.csv"
        if dest.exists():
            print(f"  âœ“ {dest.name} dÃ©jÃ  prÃ©sent.")
            continue

        print(f"  -> {dest.name}...")
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            print(f"     âœ… {dest.stat().st_size / 1e6:.1f} Mo")
        except Exception as e:
            dest.unlink(missing_ok=True)
            print(f"     âŒ {e}")

print("\n TerminÃ© : fichiers dans data/raw/")
