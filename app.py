import streamlit as st
import pandas as pd
from pathlib import Path
import plotly.express as px
import ollama
import re

# =============================================================================
# 1. CONFIGURATION DE LA PAGE STREAMLIT
# =============================================================================
st.set_page_config(
    page_title="BAAC 2025 - Plateforme IA",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 Plateforme IA d'Analyse des Accidents (BAAC 2025)")
st.caption("Projet : L'IA pour l'analyse de données - Tasnim & Binôme | Modèle local : Ollama (Llama 3.2 3B)")

# =============================================================================
# 2. CHARGEMENT DES DONNÉES NETTOYÉES
# =============================================================================
BASE_DIR = Path(__file__).resolve().parent
DOSSIER_NETTOYE = BASE_DIR / "data" / "processed" / "2025" / "nettoye"

@st.cache_data
def charger_donnees():
    try:
        usagers = pd.read_csv(DOSSIER_NETTOYE / "usagers_2025.csv", sep=";", low_memory=False)
        caract = pd.read_csv(DOSSIER_NETTOYE / "caracteristiques_2025.csv", sep=";", low_memory=False)
        return usagers, caract
    except Exception as e:
        st.error(f"Erreur de chargement des données : {e}")
        return None, None

usagers, caract = charger_donnees()

if usagers is None:
    st.error("⚠️ Fichiers nettoyés introuvables dans data/processed/2025/nettoye/")
    st.stop()

# Décodage des variables pour les graphiques
labels_grav = {"1": "Indemne", "2": "Tué", "3": "Hospitalisé", "4": "Léger"}
usagers["grav_label"] = usagers["grav"].astype(str).map(labels_grav).fillna("Autre")
usagers["an_nais_num"] = pd.to_numeric(usagers["an_nais"], errors="coerce")
usagers["age"] = 2025 - usagers["an_nais_num"]

# =============================================================================
# 3. ONGLETS DE NAVIGATION
# =============================================================================
tab1, tab2, tab3 = st.tabs([
    "📊 1. Tableau de bord & Graphiques", 
    "🤖 2. Discuter & Générer des Graphiques avec l'IA",
    "📑 3. Rapport d'analyse officiel"
])

# =============================================================
# ONGLET 1 : GRAPHIQUES ET CHIFFRES CLÉS
# =============================================================
with tab1:
    st.header("Indicateurs Clés de l'Accidentologie 2025")
    
    # Indicateurs métriques en haut
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Usagers analysés", f"{len(usagers):,}")
    c2.metric("Personnes tuées", f"{(usagers['grav_label'] == 'Tué').sum():,} (2.78%)")
    c3.metric("Blessés hospitalisés", f"{(usagers['grav_label'] == 'Hospitalisé').sum():,} (15.51%)")
    c4.metric("Âge médian", f"{usagers['age'].median():.0f} ans")
    
    st.divider()
    
    # Graphiques principaux
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        fig_pie = px.pie(
            usagers, names="grav_label", title="Répartition de la gravité corporelle",
            hole=0.4, color_discrete_sequence=["#2ecc71", "#f39c12", "#e67e22", "#e74c3c"]
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
    with col_g2:
        df_age = usagers.dropna(subset=["age"])
        df_age = df_age[(df_age["age"] >= 0) & (df_age["age"] <= 100)]
        fig_hist = px.histogram(
            df_age, x="age", color="grav_label", nbins=30,
            title="Distribution des âges par gravité",
            color_discrete_map={"Indemne": "#2ecc71", "Léger": "#f39c12", "Hospitalisé": "#e67e22", "Tué": "#e74c3c"}
        )
        st.plotly_chart(fig_hist, use_container_width=True)

# =============================================================
# ONGLET 2 : CHAT & GÉNÉRATION DE GRAPHIQUES PAR OLLAMA
# =============================================================
with tab2:
    st.header("Discuter ou Demander un Graphique à l'IA")
    st.markdown("""
    Vous pouvez poser une question d'analyse **OU** demander à Ollama de générer un graphique spécifique !  
    *Exemples : `Trace un graphique des âges par gravité` ou `Pourquoi la mortalité est plus forte chez les seniors ?`*
    """)
    
    question_user = st.text_input(
        "Votre demande :", 
        placeholder="Tapez votre question ou votre demande de graphique ici..."
    )
    
    if st.button("🚀 Demander à l'IA") and question_user:
        prompt_ia = (
            "Tu es un expert data analyst et spécialiste Python Plotly.\n"
            "La table s'appelle 'usagers' et possède les colonnes : 'grav_label' (Indemne, Léger, Hospitalisé, Tué), 'age' (0 à 100 ans), 'secu1'.\n\n"
            f"Demande de l'utilisateur : {question_user}\n\n"
            "Consignes impératives pour le code :\n"
            "1. Si un graphique est demandé, écris UNIQUEMENT une ligne simple avec Plotly Express entre balises ```python ... ``` qui crée la figure dans la variable fig.\n"
            "Utilise STRICTEMENT : px.histogram, px.pie, px.bar ou px.box.\n"
            "INTERDICTION FORMELLE : N'appelle aucune méthode comme fig.add_layout_text, fig.add_annotation ou autre fonction complexe.\n"
            "Exemple valide :\n"
            "```python\n"
            "fig = px.histogram(usagers.dropna(subset=['age']), x='age', color='grav_label', title='Distribution des âges par gravité')\n"
            "```\n"
            "2. Écris toute ton analyse textuelle EN DEHORS du bloc de code en français."
        )
        
        with st.spinner("🧠 Ollama (Llama 3.2 3B) réfléchit et prépare la réponse..."):
            try:
                reponse = ollama.chat(
                    model='llama3.2:3b',
                    messages=[{'role': 'user', 'content': prompt_ia}]
                )
                texte_ia = reponse['message']['content']
                
                # Détection et exécution du graphique
                code_match = re.search(r"```python\s*(.*?)\s*```", texte_ia, re.DOTALL)
                
                if code_match:
                    code_plotly = code_match.group(1).strip()
                    st.subheader("📊 Graphique généré dynamiquement par Ollama :")
                    
                    local_vars = {"px": px, "usagers": usagers, "pd": pd}
                    try:
                        exec(code_plotly, {}, local_vars)
                        if "fig" in local_vars:
                            st.plotly_chart(local_vars["fig"], use_container_width=True)
                            with st.expander("Voir le code Python généré"):
                                st.code(code_plotly, language="python")
                    except Exception as err_graph:
                        st.warning(f"Note graphique : {err_graph}")
                
                # Affichage de l'analyse textuelle
                st.subheader("📝 Réponse & Analyse de l'IA :")
                texte_propre = re.sub(r"```python\s*.*?\s*```", "", texte_ia, flags=re.DOTALL)
                st.write(texte_propre.strip())
                
            except Exception as e:
                st.error(f"❌ Erreur avec Ollama : {e}. Assurez-vous qu'Ollama est démarré.")

# =============================================================
# ONGLET 3 : RAPPORT OFFICIEL
# =============================================================
with tab3:
    st.header("Rapport Synthétique Généré par l'IA")
    fichier_rapport = BASE_DIR / "docs" / "rapport_analyse_ia_ollama.txt"
    if fichier_rapport.exists():
        with open(fichier_rapport, "r", encoding="utf-8") as f:
            st.text_area("Contenu du rapport :", f.read(), height=380)
    else:
        st.info("Le rapport n'a pas encore été généré.")