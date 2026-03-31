"""
Page 1 — VSM État actuel
Lead time · VA ratio · Décomposition NVA · Goulets · Flux par poste
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config import SECTORS, VA_RATIO_BENCHMARK, OEE_WARNING
from modules.data_loader import load_sector, validate_schema
from modules.vsm_engine import compute_vsm_current_state, compute_flow_matrix
from modules.bottleneck import detect_bottlenecks

st.set_page_config(page_title="VSM État actuel", page_icon="📊", layout="wide")

st.title("📊 VSM — État actuel")
st.markdown("Cartographie de la chaîne de valeur, lead time et identification des gaspillages de flux.")

# ── Sélection secteur ────────────────────────────────────────────────
sector_key = st.sidebar.selectbox(
    "Secteur",
    options=list(SECTORS.keys()),
    format_func=lambda k: SECTORS[k]["label"],
)

# ── Chargement données ───────────────────────────────────────────────
@st.cache_data
def get_data(key):
    return load_sector(key)

try:
    data = get_data(sector_key)
except Exception as e:
    st.error(f"Erreur chargement : {e}")
    st.stop()

errors = validate_schema(data)
if errors:
    st.warning("Anomalies détectées dans le schéma :\n" + "\n".join(errors))

vsm = compute_vsm_current_state(data)
by_ws = vsm["by_workstation"]
bottlenecks = detect_bottlenecks(data)

# ── KPIs globaux ─────────────────────────────────────────────────────
st.markdown("### KPIs globaux")
k1, k2, k3, k4, k5 = st.columns(5)

lt_delta = None
va_delta = f"{vsm['va_ratio_pct'] - vsm['va_benchmark_pct']:+.1f} pts vs benchmark"

k1.metric("Lead time moyen", f"{vsm['lead_time_mean_h']:.1f} h",
          f"P90 : {vsm['lead_time_p90_h']:.1f} h")
k2.metric("Lead time médian", f"{vsm['lead_time_p50_h']:.1f} h")
k3.metric("VA Ratio", f"{vsm['va_ratio_pct']:.1f} %", va_delta)
k4.metric("OEE moyen", f"{by_ws['oee_rate'].mean()*100:.1f} %")
k5.metric("Ordres analysés", f"{vsm['total_orders']:,}")

st.markdown("---")

# ── Décomposition VA / NVA ───────────────────────────────────────────
st.markdown("### Décomposition du temps par poste")

col_left, col_right = st.columns([3, 2])

with col_left:
    # Stacked bar par poste
    plot_data = []
    for _, row in by_ws.iterrows():
        name = row.get("name", row["workstation_id"])
        plot_data.extend([
            {"Poste": name, "Catégorie": "Cycle (VA)", "Temps (min)": row["cycle_time_mean"]},
            {"Poste": name, "Catégorie": "Setup", "Temps (min)": row["setup_time_mean"]},
            {"Poste": name, "Catégorie": "Attente", "Temps (min)": row["wait_time_mean"]},
            {"Poste": name, "Catégorie": "Transport", "Temps (min)": row["transport_time_mean"]},
            {"Poste": name, "Catégorie": "Retouche", "Temps (min)": row["rework_time_mean"]},
        ])

    df_plot = pd.DataFrame(plot_data)
    color_map = {
        "Cycle (VA)": "#1D9E75",
        "Setup": "#EF9F27",
        "Attente": "#E24B4A",
        "Transport": "#378ADD",
        "Retouche": "#D4537E",
    }
    fig = px.bar(
        df_plot, x="Poste", y="Temps (min)", color="Catégorie",
        color_discrete_map=color_map,
        title="Temps moyen par poste — VA vs NVA",
        height=420,
    )
    fig.update_layout(xaxis_tickangle=-30, legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    # Donut VA / NVA global
    va_val = by_ws["cycle_time_mean"].mean()
    nva_val = by_ws["nva_total"].mean()
    setup_val = by_ws["setup_time_mean"].mean()

    fig2 = go.Figure(data=[go.Pie(
        labels=["VA", "NVA", "Setup"],
        values=[va_val, nva_val, setup_val],
        hole=0.55,
        marker_colors=["#1D9E75", "#E24B4A", "#EF9F27"],
    )])
    fig2.update_traces(textposition="outside", textinfo="label+percent")
    fig2.update_layout(
        title="Répartition globale VA / NVA",
        showlegend=False,
        height=420,
        margin=dict(t=50, b=20, l=20, r=20),
    )
    fig2.add_annotation(
        text=f"{vsm['va_ratio_pct']:.0f}%<br>VA",
        x=0.5, y=0.5, font_size=20, showarrow=False
    )
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ── Distribution lead time ───────────────────────────────────────────
st.markdown("### Distribution du lead time")

fig3 = px.histogram(
    x=vsm["lead_time_distribution"],
    nbins=40,
    labels={"x": "Lead time (h)"},
    title="Distribution du lead time par ordre de fabrication",
    color_discrete_sequence=["#534AB7"],
    height=320,
)
fig3.add_vline(x=vsm["lead_time_mean_h"], line_dash="dash",
               line_color="#E24B4A", annotation_text=f"Moyenne : {vsm['lead_time_mean_h']:.1f}h")
fig3.add_vline(x=vsm["lead_time_p90_h"], line_dash="dot",
               line_color="#EF9F27", annotation_text=f"P90 : {vsm['lead_time_p90_h']:.1f}h")
st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")

# ── Tableau détail par poste ─────────────────────────────────────────
st.markdown("### Détail par poste")

display_cols = {
    "name": "Poste",
    "cycle_time_mean": "Cycle moy. (min)",
    "wait_time_mean": "Attente moy. (min)",
    "transport_time_mean": "Transport moy. (min)",
    "rework_time_mean": "Retouche moy. (min)",
    "oee_rate": "OEE",
    "utilisation": "Utilisation",
    "bottleneck_flag": "Goulet",
    "quality_cost_eur": "Coût qualité (€)",
}

disp = by_ws[[c for c in display_cols if c in by_ws.columns]].copy()
disp = disp.rename(columns=display_cols)

# Formatage
for col in ["Cycle moy. (min)", "Attente moy. (min)", "Transport moy. (min)", "Retouche moy. (min)"]:
    if col in disp.columns:
        disp[col] = disp[col].round(1)
if "OEE" in disp.columns:
    disp["OEE"] = (disp["OEE"] * 100).round(1).astype(str) + " %"
if "Utilisation" in disp.columns:
    disp["Utilisation"] = (disp["Utilisation"] * 100).round(1).astype(str) + " %"
if "Coût qualité (€)" in disp.columns:
    disp["Coût qualité (€)"] = disp["Coût qualité (€)"].round(0).astype(int)

st.dataframe(
    disp,
    use_container_width=True,
    hide_index=True,
)
