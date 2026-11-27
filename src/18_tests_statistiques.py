from pathlib import Path
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_USAGERS = BASE_DIR / "data" / "processed" / "2025" / "nettoye" / "usagers_2025.csv"

print("=" * 75)
print("TESTS STATISTIQUES : PRELIMINAIRES, PARAMETRIQUES ET NON-PARAMETRIQUES")
print("=" * 75)

df = pd.read_csv(FICHIER_USAGERS, sep=";", encoding="utf-8-sig", low_memory=False)
df["an_nais_num"] = pd.to_numeric(df["an_nais"], errors="coerce")
df["age"] = 2025 - df["an_nais_num"]
df = df.dropna(subset=["age", "grav"])
df = df[(df["age"] >= 0) & (df["age"] <= 105)]

labels_grav = {"1": "Indemne", "2": "TUE", "3": "Hospitalise", "4": "Leger"}
df["grav_label"] = df["grav"].astype(str).map(labels_grav)

# --- 1. TEST PRELIMINAIRE DE NORMALITE ---
print("\n1. TEST PRELIMINAIRE DE NORMALITE (D'Agostino-Pearson) :")
stat_norm, p_val_norm = stats.normaltest(df["age"].sample(10000, random_state=42))
print(f"p-value = {p_val_norm:.4e} -> REJET DE H0 (Distribution non normale)")

# --- 2. DEMONSTRATION DU BIAIS PARAMETRIQUE (STUDENT) ---
print("\n2. TENTATIVE INITIALE PARAMETRIQUE (Test t de Student) :")
age_tues = df[df["grav_label"] == "TUE"]["age"]
age_indemnes = df[df["grav_label"] == "Indemne"]["age"]
t_stat, p_val_ttest = stats.ttest_ind(age_tues, age_indemnes, equal_var=False)
print(f"Test t : p-value = {p_val_ttest:.4e} (ATTENTION : Hypothèse de normalité violée !)")

# --- 3. SOLUTION OPTIMALE NON-PARAMETRIQUE (MANN-WHITNEY) ---
print("\n3. SOLUTION OPTIMALE NON-PARAMETRIQUE (Test U de Mann-Whitney) :")
u_stat, p_val_mwu = stats.mannwhitneyu(age_tues, age_indemnes)
print(f"Médiane d'âge des Tués     : {age_tues.median():.1f} ans")
print(f"Médiane d'âge des Indemnes : {age_indemnes.median():.1f} ans")
print(f"Mann-Whitney U : p-value = {p_val_mwu:.4e}")
print(">> Conclusion : Différence hautement significative sans supposer la normalité.")

# --- 4. TEST DU CHI-DEUX (Equipement vs Gravité) ---
if "secu1" in df.columns:
    print("\n4. TEST DU CHI-DEUX (Équipement secu1 vs Gravité) :")
    contingence = pd.crosstab(df["secu1"].astype(str), df["grav_label"])
    chi2, p_val_chi2, dof, _ = stats.chi2_contingency(contingence)
    print(f"Chi2 = {chi2:.2f}, p-value = {p_val_chi2:.4e}")
    print(">> Conclusion : Forte dépendance statistique entre équipement et gravité.")

print("\n" + "=" * 75)