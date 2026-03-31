"""
Lean VSM Simulator — Point d'entrée principal
Lance : streamlit run app.py
"""

import streamlit as st
from config import APP_TITLE, APP_ICON, APP_LAYOUT, SIDEBAR_STATE, SECTORS

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout=APP_LAYOUT,
    initial_sidebar_state=SIDEBAR_STATE,
)

# ── Sidebar : sélection du secteur ──────────────────────────────────
with st.sidebar:
    st.title(f"{APP_ICON} {APP_TITLE}")
    st.markdown("---")

    sector_key = st.selectbox(
        "Secteur industriel",
        options=list(SECTORS.keys()),
        format_func=lambda k: SECTORS[k]["label"],
        key="sector_key",
    )

    st.markdown("---")
    st.caption("Données incluses : Chimique · FMCG · Agroalimentaire")
    st.caption("Ou uploadez vos propres CSV via chaque page.")

# ── Page d'accueil ───────────────────────────────────────────────────
st.title("🏭 Lean VSM Simulator")
st.markdown(
    """
    **Diagnostic Lean automatisé en moins d'1h — sans expertise préalable.**

    Reproduit la démarche terrain VSM : état actuel → identification des gaspillages
    → état cible → plan d'action priorisé → export PDF.
    """
)

st.markdown("---")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("### 📊 VSM État actuel")
    st.markdown("Lead time · VA ratio · Goulets d'étranglement · Cartographie")
    if st.button("Ouvrir →", key="btn_vsm"):
        st.switch_page("pages/01_vsm_etat_actuel.py")

with col2:
    st.markdown("### 🗑️ Gaspillages TIMWOOD")
    st.markdown("Scoring F×I/E · Ranking par poste · Heatmap · Top priorités")
    if st.button("Ouvrir →", key="btn_timwood"):
        st.switch_page("pages/02_gaspillages_timwood.py")

with col3:
    st.markdown("### 🎯 État cible")
    st.markdown("VSM cible · Gains temps & coûts · OEE simulé")
    if st.button("Ouvrir →", key="btn_cible"):
        st.switch_page("pages/03_etat_cible.py")

with col4:
    st.markdown("### 📋 Plan d'action")
    st.markdown("Actions priorisées · Quick wins · Export PDF")
    if st.button("Ouvrir →", key="btn_plan"):
        st.switch_page("pages/04_plan_action.py")

st.markdown("---")

# KPIs rapides sur le secteur sélectionné
st.subheader(f"Aperçu — {SECTORS[sector_key]['label']}")

try:
    from modules.data_loader import load_sector
    from modules.vsm_engine import compute_vsm_kpis

    data = load_sector(sector_key)
    kpis = compute_vsm_kpis(data)

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Lead time moyen", f"{kpis['lead_time_h']:.1f} h")
    k2.metric("VA Ratio", f"{kpis['va_ratio_pct']:.1f} %")
    k3.metric("OEE moyen", f"{kpis['oee_mean_pct']:.1f} %")
    k4.metric("Goulet identifié", kpis["bottleneck_name"])
    k5.metric("Actions quick win", kpis["quick_wins"])

except Exception as e:
    st.info("Les modules métier seront disponibles après installation complète.")
    st.caption(f"Détail : {e}")
