import json
import re
import pandas as pd
import plotly.express as px
import streamlit as st
import ollama
from pathlib import Path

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
    "🤖 2. Discuter & Générer des Graphiques avec l'IA",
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
# ONGLET 2 : CHAT & GÉNÉRATION DE GRAPHIQUES (version sécurisée)
# =============================================================
with tab2:
    st.header("Discuter ou demander un graphique à l'IA")
    st.caption("Mode texte : l'IA répond avec les chiffres calculés. "
               "Mode graphique : cochez la case. Vérifiez les chiffres avec l'onglet 4.")

    MODELE = "llama3.2:3b"   # essayez "llama3.1:8b" si votre RAM le permet
    COLS_OK = ["grav_label", "age", "secu1", "annee_fichier", "catu", "catv",
               "lum", "atm", "vma", "heure", "mois", "tue", "grave"]

    def construire_figure(spec, df):
        t, x = spec.get("type"), spec.get("x")
        y, c = spec.get("y"), spec.get("color")
        if x not in COLS_OK:
            raise ValueError(f"colonne x non autorisée : {x}")
        y = y if y in COLS_OK else None
        c = c if c in COLS_OK else None
        d = df.dropna(subset=[x])
        if t == "histogram":
            return px.histogram(d, x=x, y=y, color=c,
                                histfunc="sum" if y else "count",
                                title=spec.get("titre", "Histogramme"))
        if t == "pie":
            return px.pie(d, names=x, hole=0.4, title=spec.get("titre", "Répartition"))
        if t == "box":
            return px.box(d, x=c or x, y=y or "age", title=spec.get("titre", "Boxplot"))
        raise ValueError(f"type non autorisé : {t}")

    question_user = st.text_input(
        "Votre demande :",
        placeholder="Ex : Quelle année a eu le plus de tués ?"
    )
    veut_graphique = st.checkbox("📊 Générer un graphique")

    if st.button("🚀 Demander à l'IA") and question_user:
        # Tableau par année : TOUTES les années (indépendant du filtre latéral).
        # Si la question cite des années (ex. 2021 et 2024), on ne garde que celles-là.
        faits = (donnees.groupby("annee_fichier")
                 .agg(usagers=("num_acc", "size"), tues=("tue", "sum"),
                      part_graves=("grave", "mean"))
                 .round(3).reset_index())
        annees_q = [int(a) for a in re.findall(r"\b202[0-5]\b", question_user)]
        if annees_q:
            faits = faits[faits["annee_fichier"].isin(annees_q)]
        faits_annee = faits.to_string(index=False)

        tranches = pd.cut(usagers["age"], [-1, 14, 17, 24, 44, 64, 120],
                          labels=["0-14", "15-17", "18-24", "25-44", "45-64", "65+"])
        faits_age = (usagers.groupby(tranches, observed=True)
                     .agg(usagers=("num_acc", "size"), tues=("tue", "sum"),
                          part_graves=("grave", "mean")).round(3).to_string())

        with st.spinner("🧠 Ollama réfléchit..."):
            try:
                if veut_graphique:
                    prompt = (
                        f"Demande : {question_user}\n\n"
                        "Réponds UNIQUEMENT par un JSON de la forme "
                        '{"type": "histogram|pie|box", "x": "colonne", '
                        '"y": "colonne ou null", "color": "colonne ou null", "titre": "titre"}.\n'
                        f"Colonnes possibles : {COLS_OK}.\n"
                        "Pour compter des tués par année : type histogram, x annee_fichier, y tue.\n"
                        "Pour une répartition de la gravité : type pie, x grav_label."
                    )
                    rep = ollama.chat(model=MODELE, format="json",
                                      messages=[{"role": "user", "content": prompt}],
                                      options={"temperature": 0})
                    spec = json.loads(rep["message"]["content"])
                    st.plotly_chart(construire_figure(spec, usagers),
                                    use_container_width=True)
                    with st.expander("Spécification générée"):
                        st.json(spec)
                else:
                    prompt = (
                        f"Question : {question_user}\n\n"
                        f"Chiffres exacts par année (colonnes : année, usagers, tués, "
                        f"part de graves) :\n{faits_annee}\n\n"
                        f"Par tranche d'âge (période sélectionnée) :\n{faits_age}\n\n"
                        "Réponds en français, en 3 phrases maximum, sans code. "
                        "Utilise uniquement ces chiffres. Si l'information manque, dis-le."
                    )
                    rep = ollama.chat(model=MODELE,
                                      messages=[{"role": "user", "content": prompt}],
                                      options={"temperature": 0})
                    st.subheader("📝 Réponse")
                    st.write(rep["message"]["content"])
            except Exception as e:
                st.error(f"❌ Erreur : {e}. Vérifiez qu'Ollama tourne et reformulez la demande.")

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