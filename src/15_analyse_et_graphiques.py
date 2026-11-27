"""
Projet BAAC 2025 - Étape 15 : Analyse Exploratoire, Statistiques et Graphiques
Auteurs : Tasnim & Binôme
Objectif : Calcul des statistiques descriptives, corrélations et génération des graphiques finaux.
"""

from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# ============================================================
# 1. CONFIGURATION
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent

# Dossier contenant vos fichiers nettoyés par l'étape 13
DOSSIER_ENTREE = BASE_DIR / "data" / "processed" / "2025" / "nettoye"
DOSSIER_SORTIE_FIG = BASE_DIR / "docs" / "figures"
DOSSIER_SORTIE_FIG.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 11

print("\n========== ETAPE 15 : ANALYSE ET VISUALISATIONS ==========")

# 2. Chargement des fichiers propres
caract = pd.read_csv(DOSSIER_ENTREE / "caracteristiques_2025.csv", sep=";", encoding="utf-8-sig", low_memory=False)
usagers = pd.read_csv(DOSSIER_ENTREE / "usagers_2025.csv", sep=";", encoding="utf-8-sig", low_memory=False)
vehicules = pd.read_csv(DOSSIER_ENTREE / "vehicules_2025.csv", sep=";", encoding="utf-8-sig", low_memory=False)
lieux = pd.read_csv(DOSSIER_ENTREE / "lieux_2025.csv", sep=";", encoding="utf-8-sig", low_memory=False)

print(f"Fichiers chargés avec succès depuis : {DOSSIER_ENTREE}")

# ============================================================
# 3. STATISTIQUES DESCRIPTIVES METIER
# ============================================================
print("\n--- 1. Répartition de la gravité des usagers ---")
labels_grav = {"1": "Indemne", "2": "Tué", "3": "Blessé hospitalisé", "4": "Blessé léger"}
usagers["grav_label"] = usagers["grav"].astype(str).map(labels_grav).fillna("Non renseigné")

stats_grav = usagers["grav_label"].value_counts()
stats_grav_pct = (usagers["grav_label"].value_counts(normalize=True) * 100).round(2)
bilan_grav = pd.DataFrame({"Nombre": stats_grav, "Pourcentage (%)": stats_grav_pct})
print(bilan_grav)

# Calcul de l'âge
if "an_nais" in usagers.columns:
    usagers["an_nais_num"] = pd.to_numeric(usagers["an_nais"], errors="coerce")
    usagers["age"] = 2025 - usagers["an_nais_num"]
    usagers.loc[(usagers["age"] < 0) | (usagers["age"] > 105), "age"] = np.nan
    print("\n--- 2. Statistiques sur l'âge des usagers ---")
    print(usagers["age"].describe().round(1))

# ============================================================
# 4. FUSION DES DONNEES POUR ANALYSE CROISEE
# ============================================================
# Jointure Usagers + Caractéristiques (météo, luminosité)
df_analyse = usagers.merge(caract, on="Num_Acc", how="inner", suffixes=("_usag", "_caract"))
print(f"\nTable fusionnée pour analyse croisée : {len(df_analyse)} lignes")

# ============================================================
# 5. GENERATION DES GRAPHIQUES METIERS
# ============================================================

# --- GRAPHIQUE 1 : Répartition de la gravité corporelle ---
plt.figure(figsize=(8, 5))
couleurs = {"Indemne": "#2ecc71", "Blessé léger": "#f39c12", "Blessé hospitalisé": "#e67e22", "Tué": "#e74c3c", "Non renseigné": "#95a5a6"}
ordre = ["Indemne", "Blessé léger", "Blessé hospitalisé", "Tué"]

sns.countplot(data=usagers, x="grav_label", order=ordre, palette=couleurs)
plt.title("Répartition de la gravité des blessures (BAAC 2025)", fontsize=13, fontweight="bold")
plt.xlabel("Gravité")
plt.ylabel("Nombre d'usagers")
plt.tight_layout()
plt.savefig(DOSSIER_SORTIE_FIG / "01_gravite_usagers.png", dpi=300)
plt.close()
print("✓ Graphique 1 généré : 01_gravite_usagers.png")

# --- GRAPHIQUE 2 : Efficacité des équipements de sécurité (secu1) ---
if "secu1" in usagers.columns:
    # Conversion robuste en numérique (gère 1 et 1.0)
    secu_num = pd.to_numeric(usagers["secu1"], errors="coerce")
    labels_secu = {
        1: "Ceinture", 2: "Casque", 3: "Dispositif enfant",
        4: "Gilet", 5: "Airbag", 8: "Non équipé", 9: "Autre"
    }
    usagers["secu_label"] = secu_num.map(labels_secu)
    
    top_secu = usagers[usagers["secu_label"].isin(["Ceinture", "Casque", "Non équipé"])]
    if not top_secu.empty:
        plt.figure(figsize=(9, 5))
        croisement_secu = pd.crosstab(top_secu["secu_label"], top_secu["grav_label"], normalize="index") * 100
        cols_presentes = [c for c in ordre if c in croisement_secu.columns]
        croisement_secu = croisement_secu[cols_presentes]
        croisement_secu.plot(kind="bar", stacked=True, color=["#2ecc71", "#f39c12", "#e67e22", "#e74c3c"], figsize=(9, 5))
        plt.title("Impact de l'équipement de sécurité sur la gravité (%)", fontsize=13, fontweight="bold")
        plt.xlabel("Équipement de sécurité")
        plt.ylabel("Pourcentage (%)")
        plt.xticks(rotation=0)
        plt.legend(title="Gravité")
        plt.tight_layout()
        plt.savefig(DOSSIER_SORTIE_FIG / "02_impact_equipement_securite.png", dpi=300)
        plt.close()
        print("✓ Graphique 2 généré : 02_impact_equipement_securite.png")

# --- GRAPHIQUE 3 : Pyramide des âges et gravité ---
if "age" in usagers.columns:
    plt.figure(figsize=(10, 5))
    sns.histplot(
        data=usagers.dropna(subset=["age"]),
        x="age",
        hue="grav_label",
        hue_order=ordre,
        palette=couleurs,
        multiple="stack",
        bins=35
    )
    plt.title("Distribution des usagers accidentés selon l'âge", fontsize=13, fontweight="bold")
    plt.xlabel("Âge de l'usager")
    plt.ylabel("Nombre d'usagers")
    plt.tight_layout()
    plt.savefig(DOSSIER_SORTIE_FIG / "03_distribution_age_gravite.png", dpi=300)
    plt.close()
    print("✓ Graphique 3 généré : 03_distribution_age_gravite.png")

# --- GRAPHIQUE 4 : Conditions atmosphériques (atm) ---
if "atm" in df_analyse.columns:
    # Conversion robuste en numérique (gère 1 et 1.0)
    atm_num = pd.to_numeric(df_analyse["atm"], errors="coerce")
    labels_atm = {
        1: "Normale", 2: "Pluie légère", 3: "Pluie forte", 4: "Neige - grêle",
        5: "Brouillard", 6: "Vent fort", 7: "Éblouissant", 8: "Couvert", 9: "Autre"
    }
    df_analyse["atm_label"] = atm_num.map(labels_atm)
    top_atm = df_analyse["atm_label"].dropna().value_counts().head(6)
    
    if not top_atm.empty:
        plt.figure(figsize=(9, 5))
        sns.barplot(x=top_atm.values, y=top_atm.index, palette="Blues_r", hue=top_atm.index, legend=False)
        plt.title("Nombre d'usagers impliqués selon les conditions météo (atm)", fontsize=13, fontweight="bold")
        plt.xlabel("Nombre d'usagers")
        plt.ylabel("Météo")
        plt.tight_layout()
        plt.savefig(DOSSIER_SORTIE_FIG / "04_accidents_par_meteo.png", dpi=300)
        plt.close()
        print("✓ Graphique 4 généré : 04_accidents_par_meteo.png")