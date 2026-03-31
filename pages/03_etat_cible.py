"""
Page 3 — VSM État cible
Simulation des gains · Sliders interactifs · Comparaison actuel vs cible
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from config import SECTORS, TARGET_WAIT_REDUCTION, TARGET_TRANSPORT_REDUCTION
from config import TARGET_REWORK_REDUCTION, TARGET_OEE_GAIN, TARGET_SETUP_REDUCTION
from modules.data_loader import load_sector
from modules.vsm_target import compute_target_state, compute_target_by_workstation

st.set_page_config(page_title="VSM État cible", page_icon="🎯", layout="wide")

st.title("🎯 VSM — État cible")
st.markdown("Simulation des gains potentiels après mise en œuvre des actions Lean.")

sector_key = st.sidebar.selectbox(
    "Secteur",
    options=list(SECTORS.keys()),
    format_func=lambda k: SECTORS[k]["label"],
)

# ── Paramètres simulables ────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.markdown("### Hypothèses de gains")

wait_red = st.sidebar.slider("Réduction attente (%)", 10, 70,
                              int(TARGET_WAIT_REDUCTION * 100), step=5) / 100
transport_red = st.sidebar.slider("Réduction transport (%)", 10, 60,
                                   int(TARGET_TRANSPORT_REDUCTION * 100), step=5) / 100
rework_red = st.sidebar.slider("Réduction retouche (%)", 20, 80,
                                int(TARGET_REWORK_REDUCTION * 100), step=5) / 100
oee_gain = st.sidebar.slider("Gain OEE goulet (pts)", 5, 25,
                               int(TARGET_OEE_GAIN * 100), step=1) / 100
setup_red = st.sidebar.slider("Réduction setup SMED (%)", 10, 50,
                               int(TARGET_SETUP_REDUCTION * 100), step=5) / 100

@st.cache_data
def get_data(key):
    return load_sector(key)

data = get_data(sector_key)

params = {
    "wait_reduction": wait_red,
    "transport_reduction": transport_red,
    "rework_reduction": rework_red,
    "oee_gain": oee_gain,
    "setup_reduction": setup_red,
}

result = compute_target_state(data, params)
c = result["current"]
t = result["target"]
g = result["gains"]

# ── KPIs gains ───────────────────────────────────────────────────────
st.markdown("### Gains simulés")
k1, k2, k3, k4, k5 = st.columns(5)

k1.metric("Lead time", f"{t['lead_time_h']:.1f} h",
          f"-{g['lead_time_reduction_h']:.1f} h ({g['lead_time_reduction_pct']:.0f}%)",
          delta_color="inverse")
k2.metric("VA Ratio cible", f"{t['va_ratio_pct']:.1f} %",
          f"+{g['va_ratio_gain_pts']:.1f} pts")
k3.metric("OEE goulet", f"{t['oee_pct']:.1f} %",
          f"+{g['oee_gain_pts']:.1f} pts")
k4.metric("Économie stockage", f"{g['storage_saving_eur']:,.0f} €")
k5.metric("Économie qualité", f"{g['quality_saving_eur']:,.0f} €")

st.markdown("---")

# ── Waterfall lead time ──────────────────────────────────────────────
st.markdown("### Décomposition du gain lead time")

categories = ["Lead time actuel", "- Réduction attente", "- Réduction transport",
              "- Réduction retouche", "- Réduction setup", "Lead time cible"]

wait_save = (c["wait_min"] - t["wait_min"]) / 60
transport_save = (c["transport_min"] - t["transport_min"]) / 60
rework_save = (c["rework_min"] - t["rework_min"]) / 60
setup_save = (c["setup_min"] - t["setup_min"]) / 60

fig_wf = go.Figure(go.Waterfall(
    name="Lead time (h)",
    orientation="v",
    measure=["absolute", "relative", "relative", "relative", "relative", "total"],
    x=categories,
    y=[c["lead_time_h"], -wait_save, -transport_save, -rework_save, -setup_save, 0],
    connector={"line": {"color": "var(--color-border-tertiary)"}},
    decreasing={"marker": {"color": "#1D9E75"}},
    increasing={"marker": {"color": "#E24B4A"}},
    totals={"marker": {"color": "#534AB7"}},
    text=[f"{c['lead_time_h']:.1f}h", f"-{wait_save:.1f}h",
          f"-{transport_save:.1f}h", f"-{rework_save:.1f}h",
          f"-{setup_save:.1f}h", f"{t['lead_time_h']:.1f}h"],
    textposition="outside",
))
fig_wf.update_layout(height=400, showlegend=False,
                      yaxis_title="Lead time (h)", xaxis_tickangle=-15)
st.plotly_chart(fig_wf, use_container_width=True)

st.markdown("---")

# ── Comparaison actuel vs cible par poste ────────────────────────────
st.markdown("### Comparaison par poste — actuel vs cible")

target_ws = compute_target_by_workstation(data, params)

fig_compare = go.Figure()
fig_compare.add_trace(go.Bar(
    name="Lead time actuel",
    x=target_ws["name"],
    y=target_ws["lt_current"],
    marker_color="#E24B4A",
))
fig_compare.add_trace(go.Bar(
    name="Lead time cible",
    x=target_ws["name"],
    y=target_ws["lt_target"],
    marker_color="#1D9E75",
))
fig_compare.update_layout(
    barmode="group",
    height=380,
    yaxis_title="Temps moyen (min)",
    xaxis_tickangle=-20,
    legend_title_text="",
)
st.plotly_chart(fig_compare, use_container_width=True)

# ── Tableau gains par poste ──────────────────────────────────────────
st.markdown("### Gains détaillés par poste")

disp = target_ws[["name", "lt_current", "lt_target", "lt_gain_min", "lt_gain_pct"]].copy()
disp.columns = ["Poste", "LT actuel (min)", "LT cible (min)", "Gain (min)", "Gain (%)"]
disp["LT actuel (min)"] = disp["LT actuel (min)"].round(1)
disp["LT cible (min)"] = disp["LT cible (min)"].round(1)
disp["Gain (min)"] = disp["Gain (min)"].round(1)
disp["Gain (%)"] = disp["Gain (%)"].round(1)

st.dataframe(
    disp,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Gain (%)": st.column_config.ProgressColumn(
            "Gain (%)", min_value=0, max_value=80, format="%.1f%%"
        ),
    },
)

# ── Total gains financiers ───────────────────────────────────────────
st.markdown("---")
st.markdown("### Bilan financier estimé")

col1, col2, col3 = st.columns(3)
col1.metric("Économie stockage", f"{g['storage_saving_eur']:,.0f} €/période")
col2.metric("Économie qualité/rebut", f"{g['quality_saving_eur']:,.0f} €/période")
col3.metric("Total estimé", f"{g['total_saving_eur']:,.0f} €/période",
            delta=f"+{g['total_saving_eur']/max(c['storage_cost_eur']+c['quality_cost_eur'],1)*100:.0f}% d'économie")

st.caption("Hypothèses basées sur les distributions historiques des datasets. "
           "Ajuster les sliders en sidebar pour explorer différents scénarios.")
