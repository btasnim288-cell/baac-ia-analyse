"""
Séries temporelles BAAC 2020-2025 (méthode du cours, chapitre 5)
Entrée  : data/processed/baac_clean.csv
Sorties : docs/figures/10_*.png, data/processed/serie_mensuelle.csv,
          data/processed/resultats_modeles_serie.csv, data/processed/prevision_2026.csv
"""
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "data" / "processed" / "baac_clean.csv"
FIG = BASE_DIR / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# Mois fortement perturbés par les confinements (approximatif, à ajuster si besoin)
COVID_MOIS = ["2020-03", "2020-04", "2020-05", "2020-11"]

# ------------------------------------------------------------------
# 1. Série mensuelle (index temporel, cours p. 16-18)
# ------------------------------------------------------------------
df = pd.read_csv(SRC, sep=";", usecols=["num_acc", "annee_fichier", "mois", "tue"],
                 low_memory=False)
df["date"] = pd.to_datetime(
    df["annee_fichier"].astype(int).astype(str) + "-"
    + df["mois"].astype(int).astype(str).str.zfill(2) + "-01")

mensuel = pd.DataFrame({
    "accidents": df.groupby("date")["num_acc"].nunique(),
    "tues": df.groupby("date")["tue"].sum(),
}).asfreq("MS")

print(f"Série mensuelle : {len(mensuel)} points, de {mensuel.index.min():%Y-%m} "
      f"à {mensuel.index.max():%Y-%m}")
if len(mensuel) != 72 or mensuel.isna().any().any():
    raise SystemExit("La série n'a pas 72 mois complets : vérifiez baac_clean.csv")
mensuel.to_csv(BASE_DIR / "data" / "processed" / "serie_mensuelle.csv", sep=";")

exog = pd.DataFrame(
    {"covid": mensuel.index.strftime("%Y-%m").isin(COVID_MOIS).astype(int)},
    index=mensuel.index)


def sauver(nom):
    plt.tight_layout()
    plt.savefig(FIG / nom, dpi=200)
    plt.close()
    print("  ✓", nom)


def test_adf(x, nom):
    """Test de Dickey-Fuller augmenté. H0 : la série n'est pas stationnaire."""
    stat, p = adfuller(x.dropna(), autolag="AIC")[:2]
    verdict = "stationnaire (H0 rejetée)" if p < 0.05 else "NON stationnaire (H0 non rejetée)"
    print(f"  ADF {nom:<26} stat = {stat:7.3f}   p-value = {p:.4f}   -> {verdict}")


def rmse(reel, prevu):
    return float(np.sqrt(np.mean((np.asarray(reel) - np.asarray(prevu)) ** 2)))


# ------------------------------------------------------------------
# 2. Analyse d'une série
# ------------------------------------------------------------------
def analyser(cle, titre):
    s = mensuel[cle]
    print("\n" + "=" * 72 + f"\n{titre}\n" + "=" * 72)

    # --- a) Visualisation
    plt.figure(figsize=(11, 4))
    plt.plot(s.index, s.values, marker="o", ms=3)
    for m in COVID_MOIS:
        plt.axvline(pd.Timestamp(m + "-01"), color="red", alpha=0.2)
    plt.title(f"{titre} (traits rouges : mois de confinement)")
    plt.grid(alpha=0.3)
    sauver(f"10_{cle}_serie.png")

    # --- b) Décomposition additive / multiplicative (cours p. 22-30)
    for modele in ("additive", "multiplicative"):
        res = seasonal_decompose(s, model=modele, period=12)
        fig = res.plot()
        fig.set_size_inches(10, 8)
        fig.suptitle(f"{titre} : décomposition {modele}")
        fig.tight_layout()
        fig.savefig(FIG / f"10_{cle}_decomposition_{modele}.png", dpi=200)
        plt.close(fig)
        amp = res.seasonal.max() - res.seasonal.min()
        print(f"  Décomposition {modele:<14} amplitude saisonnière = {amp:.3f}")
    print("  -> Comparez visuellement les deux : si l'amplitude des pics est constante,")
    print("     le modèle additif convient ; si elle suit le niveau, le multiplicatif.")

    # --- c) Stationnarité (cours p. 46-48, 50-52)
    print("\n  Tests de stationnarité :")
    test_adf(s, "série brute")
    test_adf(s.diff(1), "différence d'ordre 1")
    sd = s.diff(1).diff(12)
    test_adf(sd, "différence 1 + saisonnière 12")

    # --- d) ACF / PACF sur la série différenciée (cours p. 37-42, 87-91)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    plot_acf(sd.dropna(), lags=20, ax=ax[0], title="ACF (série différenciée)")
    plot_pacf(sd.dropna(), lags=20, ax=ax[1], title="PACF (série différenciée)")
    sauver(f"10_{cle}_acf_pacf.png")

    # --- e) Modèles SARIMA, comparés par BIC et RMSE (cours p. 93-95, 106-116)
    train, test = s[:"2024-12"], s["2025-01":]
    ex_tr, ex_te = exog.loc[train.index], exog.loc[test.index]

    candidats = {
        "SARIMA(0,1,1)(0,1,1)12": ((0, 1, 1), (0, 1, 1, 12)),   # modèle du cours
        "SARIMA(1,1,0)(0,1,1)12": ((1, 1, 0), (0, 1, 1, 12)),
        "SARIMA(1,1,1)(0,1,1)12": ((1, 1, 1), (0, 1, 1, 12)),
        "SARIMA(0,1,1)(0,1,0)12": ((0, 1, 1), (0, 1, 0, 12)),
    }

    lignes = [{"modele": "Naïf saisonnier (même mois N-1)", "AIC": np.nan, "BIC": np.nan,
               "RMSE_2025": rmse(test, train.iloc[-12:])}]
    ajustes = {}
    for nom, (o, so) in candidats.items():
        try:
            res = SARIMAX(train, exog=ex_tr, order=o, seasonal_order=so,
                          enforce_stationarity=False,
                          enforce_invertibility=False).fit(disp=False)
            prev = res.get_forecast(12, exog=ex_te).predicted_mean
            lignes.append({"modele": nom, "AIC": res.aic, "BIC": res.bic,
                           "RMSE_2025": rmse(test, prev)})
            ajustes[nom] = res
        except Exception as e:
            print(f"  ⚠️ {nom} non ajusté : {e}")

    tab = pd.DataFrame(lignes).round(2)
    print("\n  Comparaison des modèles (entraînement 2020-2024, test 2025) :")
    print(tab.to_string(index=False))
    tab.insert(0, "serie", cle)
    tab.to_csv(BASE_DIR / "data" / "processed" / "resultats_modeles_serie.csv",
               sep=";", index=False, mode="a",
               header=not (BASE_DIR / "data" / "processed" / "resultats_modeles_serie.csv").exists())

    if not ajustes:
        print("  Aucun modèle ajusté.")
        return
    meilleur = min(ajustes, key=lambda k: ajustes[k].bic)
    print(f"\n  Meilleur modèle selon le BIC : {meilleur}")

    # --- f) Prévision 2025 avec intervalle de confiance à 95 %
    fc = ajustes[meilleur].get_forecast(12, exog=ex_te)
    ic = fc.conf_int(alpha=0.05)
    plt.figure(figsize=(11, 4.5))
    plt.plot(train.index, train.values, label="Entraînement 2020-2024")
    plt.plot(test.index, test.values, color="black", marker="o", label="Réel 2025")
    plt.plot(test.index, fc.predicted_mean, color="red", marker="o", label="Prévision")
    plt.fill_between(test.index, ic.iloc[:, 0], ic.iloc[:, 1], color="red", alpha=0.15,
                     label="Intervalle de confiance 95 %")
    plt.title(f"{titre} : prévision 2025 ({meilleur})")
    plt.legend(); plt.grid(alpha=0.3)
    sauver(f"10_{cle}_prevision_2025.png")

    # --- g) Réajustement sur 2020-2025, prévision 2026 (non observée)
    o, so = candidats[meilleur]
    final = SARIMAX(s, exog=exog, order=o, seasonal_order=so,
                    enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    futur = pd.date_range("2026-01-01", periods=12, freq="MS")
    ex_fut = pd.DataFrame({"covid": 0}, index=futur)
    f26 = final.get_forecast(12, exog=ex_fut)
    ic26 = f26.conf_int(alpha=0.05)
    sortie = pd.DataFrame({"serie": cle, "date": futur,
                           "prevision": f26.predicted_mean.values,
                           "bas_95": ic26.iloc[:, 0].values,
                           "haut_95": ic26.iloc[:, 1].values}).round(1)
    chemin = BASE_DIR / "data" / "processed" / "prevision_2026.csv"
    sortie.to_csv(chemin, sep=";", index=False, mode="a", header=not chemin.exists())

    plt.figure(figsize=(11, 4.5))
    plt.plot(s.index, s.values, label="Observé 2020-2025")
    plt.plot(futur, f26.predicted_mean, color="red", marker="o", label="Prévision 2026")
    plt.fill_between(futur, ic26.iloc[:, 0], ic26.iloc[:, 1], color="red", alpha=0.15,
                     label="Intervalle de confiance 95 %")
    plt.title(f"{titre} : prévision 2026 ({meilleur})")
    plt.legend(); plt.grid(alpha=0.3)
    sauver(f"10_{cle}_prevision_2026.png")


# Repartir de fichiers de résultats vides à chaque exécution
for f in ("resultats_modeles_serie.csv", "prevision_2026.csv"):
    (BASE_DIR / "data" / "processed" / f).unlink(missing_ok=True)

analyser("accidents", "Nombre mensuel d'accidents")
analyser("tues", "Nombre mensuel d'usagers tués")

print("\n✅ Terminé : figures dans docs/figures/, résultats dans data/processed/")