import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path

from agent_ia import preparer, repondre   # agent_ia.py doit être à côté de app.py

# =============================================================================
# 1. CONFIGURATION DE LA PAGE
# =============================================================================
st.set_page_config(
    page_title="BAAC 2020-2025 - Plateforme IA",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Plateforme IA d'Analyse des Accidents (BAAC 2020-2025)")
st.caption("Projet : L'IA pour l'analyse de données - Tasnim & Binôme | Modèle local : Ollama (Llama 3.2 3B)")

# =============================================================================
# 2. CHARGEMENT DES DONNÉES (toutes les années)
# =============================================================================
BASE_DIR = Path(__file__).resolve().parent
FICHIER = BASE_DIR / "data" / "processed" / "baac_clean.csv"

COLONNES = ["num_acc", "annee_fichier", "mois", "heure", "grav", "tue", "grave",
            "age", "catu", "catv", "lum", "atm", "vma", "secu1"]


@st.cache_data
def charger_donnees():
    try:
        return pd.read_csv(FICHIER, sep=";", usecols=COLONNES, low_memory=False)
    except Exception as e:
        st.error(f"Erreur de chargement des données : {e}")
        return None


donnees = charger_donnees()
if donnees is None:
    st.error("⚠️ Fichier introuvable : data/processed/baac_clean.csv")
    st.stop()


@st.cache_data
def base_agent():
    """Table complète + colonnes dérivées (gravité en texte, tranche d'âge) pour l'agent."""
    return preparer(donnees)


# Sélecteur d'années (barre latérale)
annees_dispo = sorted(int(a) for a in donnees["annee_fichier"].unique())
st.sidebar.header("Filtres")
annees_choisies = st.sidebar.multiselect("Années", annees_dispo, default=annees_dispo)
if not annees_choisies:
    st.warning("Sélectionnez au moins une année dans la barre latérale.")
    st.stop()

usagers = donnees[donnees["annee_fichier"].isin(annees_choisies)].copy()

labels_grav = {1: "Indemne", 2: "Tué", 3: "Hospitalisé", 4: "Léger"}
usagers["grav_label"] = usagers["grav"].astype(int).map(labels_grav).fillna("Autre")

if len(annees_choisies) == 1:
    PERIODE = str(annees_choisies[0])
else:
    PERIODE = f"{min(annees_choisies)}-{max(annees_choisies)}"

COULEURS_GRAV = {"Indemne": "#2ecc71", "Léger": "#f39c12",
                 "Hospitalisé": "#e67e22", "Tué": "#e74c3c"}

# =============================================================================
# 3. ONGLETS
# =============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 1. Tableau de bord & Graphiques",
    "🤖 2. Agent IA : questions & graphiques",
    "📑 3. Rapport d'analyse officiel",
    "📈 4. Comparaison entre années"
])

# =============================================================
# ONGLET 1 : TABLEAU DE BORD
# =============================================================
with tab1:
    st.header(f"Indicateurs Clés de l'Accidentologie {PERIODE}")

    nb_tues = int((usagers["grav_label"] == "Tué").sum())
    nb_hosp = int((usagers["grav_label"] == "Hospitalisé").sum())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Usagers analysés", f"{len(usagers):,}")
    c2.metric("Personnes tuées", f"{nb_tues:,} ({nb_tues / len(usagers) * 100:.2f}%)")
    c3.metric("Blessés hospitalisés", f"{nb_hosp:,} ({nb_hosp / len(usagers) * 100:.2f}%)")
    c4.metric("Âge médian", f"{usagers['age'].median():.0f} ans")

    st.divider()

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        fig_pie = px.pie(
            usagers, names="grav_label", title="Répartition de la gravité corporelle",
            hole=0.4, color="grav_label", color_discrete_map=COULEURS_GRAV
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_g2:
        df_age = usagers.dropna(subset=["age"])
        df_age = df_age[(df_age["age"] >= 0) & (df_age["age"] <= 100)].copy()
        df_age["tranche"] = (df_age["age"] // 5 * 5).astype(int)
        agg_age = df_age.groupby(["tranche", "grav_label"]).size().reset_index(name="count")
        fig_hist = px.bar(
            agg_age, x="tranche", y="count", color="grav_label",
            title="Distribution des âges par gravité (tranches de 5 ans)",
            color_discrete_map=COULEURS_GRAV
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    st.divider()
    st.subheader("Évolution par année")
    par_annee = (usagers.groupby("annee_fichier")
                 .agg(usagers=("num_acc", "size"), tues=("tue", "sum"))
                 .reset_index())
    cg1, cg2 = st.columns(2)
    cg1.plotly_chart(px.bar(par_annee, x="annee_fichier", y="usagers",
                            title="Usagers impliqués par année"), use_container_width=True)
    cg2.plotly_chart(px.bar(par_annee, x="annee_fichier", y="tues",
                            title="Usagers tués par année"), use_container_width=True)

# =============================================================
# ONGLET 2 : AGENT IA (Ollama comprend, Python calcule, Plotly trace)
# =============================================================
with tab2:
    st.header("🤖 Agent IA : posez n'importe quelle question")
    st.caption("Ollama comprend la question, Python calcule les chiffres, "
               "le graphique est choisi selon la demande. "
               "Les années citées dans la question priment sur la barre latérale.")
    st.markdown(
        "*Exemples : `Quelle année a eu le plus de tués ?` · `Camembert de la gravité` · "
        "`Part de graves selon l'heure` · `Usagers par tranche d'âge et par gravité` · "
        "`Compare les tués en 2021 et 2024`*"
    )

    question = st.text_input("Votre question :")

    if st.button("🚀 Demander à l'agent") and question:
        with st.spinner("🧠 L'agent réfléchit..."):
            try:
                res = repondre(question, base_agent(), annees_choisies)
                st.subheader("📝 Réponse")
                st.write(res["texte"])
                st.plotly_chart(res["fig"], use_container_width=True)
                with st.expander("Tableau calculé"):
                    st.dataframe(res["table"], hide_index=True)
                with st.expander("Comment l'agent a compris la question"):
                    st.json(res["spec"])
            except Exception as e:
                st.error(f"❌ {e}")

# =============================================================
# ONGLET 3 : RAPPORT
# =============================================================
with tab3:
    st.header("Rapport synthétique 2020-2025")
    fichier_rapport = BASE_DIR / "docs" / "analyse_resume.md"
    if fichier_rapport.exists():
        st.markdown(fichier_rapport.read_text(encoding="utf-8"))
        st.caption("Texte calculé automatiquement à partir des données (toutes années).")
    else:
        st.info("Rapport non généré. Lancez : python src\\08_graphiques_annees.py, "
                "python src\\05_modele_gravite.py puis python src\\09b_analyse_texte.py")

# =============================================================
# ONGLET 4 : COMPARAISON ENTRE ANNÉES (toutes les années, sans filtre)
# =============================================================
with tab4:
    st.header("Comparaison entre années")
    st.caption("2020 est une année atypique (confinements liés au Covid-19).")

    resume = (donnees.groupby("annee_fichier")
              .agg(accidents=("num_acc", "nunique"), usagers=("num_acc", "size"),
                   tues=("tue", "sum"), graves=("grave", "sum"),
                   part_graves=("grave", "mean"))
              .reset_index())
    resume["part_graves"] = (resume["part_graves"] * 100).round(1)
    st.dataframe(resume, hide_index=True, use_container_width=True)

    d1, d2 = st.columns(2)
    d1.plotly_chart(px.line(resume, x="annee_fichier", y="accidents", markers=True,
                            title="Accidents par année"), use_container_width=True)
    d2.plotly_chart(px.line(resume, x="annee_fichier", y="tues", markers=True,
                            title="Usagers tués par année"), use_container_width=True)

    heure = donnees.groupby(["heure", "annee_fichier"])["grave"].mean().reset_index()
    heure["annee_fichier"] = heure["annee_fichier"].astype(str)
    st.plotly_chart(px.line(heure, x="heure", y="grave", color="annee_fichier",
                            title="Part d'usagers graves selon l'heure"),
                    use_container_width=True)