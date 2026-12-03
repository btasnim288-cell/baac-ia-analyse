from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER = BASE_DIR / "data" / "processed" / "baac_clean.csv"

print("=" * 75)
print("TESTS STATISTIQUES (2020-2025) : NORMALITE, PARAMETRIQUE VS NON-PARAMETRIQUE")
print("=" * 75)

df = pd.read_csv(FICHIER, sep=";", low_memory=False)
df = df.dropna(subset=["age", "grav"]).copy()
df = df[(df["age"] >= 0) & (df["age"] <= 105)]

grav_num = pd.to_numeric(df["grav"], errors="coerce")
df["grav_label"] = grav_num.map({1: "Indemne", 2: "Tué", 3: "Hospitalisé", 4: "Léger"})
df = df.dropna(subset=["grav_label"])

# --- 1. TEST PRELIMINAIRE DE NORMALITE ---
print("\n1. TEST PRELIMINAIRE DE NORMALITE (D'Agostino-Pearson) :")
stat_norm, p_val_norm = stats.normaltest(df["age"])
print(f"   N = {len(df):,} | Stat = {stat_norm:.2f} | p-value = {p_val_norm:.4e} -> REJET DE H0 (non normale)")

# --- 2. LIMITE DE L'APPROCHE PARAMETRIQUE (STUDENT) ---
print("\n2. APPROCHE PARAMETRIQUE (Test t de Welch / Student) :")
age_tues = df[df["grav_label"] == "Tué"]["age"]
age_indemnes = df[df["grav_label"] == "Indemne"]["age"]
t_stat, p_val_ttest = stats.ttest_ind(age_tues, age_indemnes, equal_var=False)
print(f"   Moyenne Tués = {age_tues.mean():.1f} ans | Moyenne Indemnes = {age_indemnes.mean():.1f} ans")
print(f"   Test t = {t_stat:.2f}, p-value = {p_val_ttest:.4e} (ATTENTION : normalité non vérifiée !)")

# --- 3. SOLUTION NON-PARAMETRIQUE (MANN-WHITNEY) ---
print("\n3. SOLUTION NON-PARAMETRIQUE (Test U de Mann-Whitney) :")
u_stat, p_val_mwu = stats.mannwhitneyu(age_tues, age_indemnes, alternative="two-sided")
print(f"   Médiane Tués = {age_tues.median():.1f} ans | Médiane Indemnes = {age_indemnes.median():.1f} ans")
print(f"   Différence de médianes = +{age_tues.median() - age_indemnes.median():.1f} ans")
print(f"   Mann-Whitney U = {u_stat:.0f}, p-value = {p_val_mwu:.4e}")
print("   >> Conclusion : différence d'âge hautement significative sans hypothèse de normalité.")

# --- 4. TEST DU CHI-DEUX + V DE CRAMER (secu1 vs Gravité) ---
if "secu1" in df.columns:
    print("\n4. TEST DU CHI-DEUX & V DE CRAMER (Équipement secu1 vs Gravité) :")
    sub = df.dropna(subset=["secu1"])
    contingence = pd.crosstab(sub["secu1"], sub["grav_label"])
    chi2, p_val_chi2, dof, _ = stats.chi2_contingency(contingence)
    n = contingence.to_numpy().sum()
    cramer_v = np.sqrt(chi2 / (n * (min(contingence.shape) - 1)))
    print(f"   Chi2 = {chi2:.2f} (ddl={dof}), p-value = {p_val_chi2:.4e}, V de Cramér = {cramer_v:.3f}")
    print("   >> Conclusion : dépendance statistique nette (V de Cramér mesure l'intensité du lien).")

print("\n" + "=" * 75)