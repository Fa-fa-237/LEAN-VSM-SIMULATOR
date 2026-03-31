"""
Page 2 — Gaspillages TIMWOOD
Scoring F×I/E · Heatmap poste × type · Top priorités · Tendance mensuelle
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from config import SECTORS, TIMWOOD_LABELS, TIMWOOD_COLORS
from modules.data_loader import load_sector
from modules.timwood_scorer import (
    compute_timwood_summary,
    compute_timwood_by_workstation,
    get_top_actions,
    compute_waste_trend,
    score_formula_explanation,
)

st.set_page_config(page_title="Gaspillages TIMWOOD", page_icon="🗑️", layout="wide")

st.title("🗑️ Gaspillages TIMWOOD")
st.markdown("Identification, scoring et priorisation des 7 types de gaspillages Lean.")

sector_key = st.sidebar.selectbox(
    "Secteur",
    options=list(SECTORS.keys()),
    format_func=lambda k: SECTORS[k]["label"],
)

with st.sidebar.expander("Formule de scoring"):
    st.markdown(score_formula_explanation())

@st.cache_data
def get_data(key):
    return load_sector(key)

data = get_data(sector_key)
summary = compute_timwood_summary(data)
top_actions = get_top_actions(data, n=15)
trend = compute_waste_trend(data)

# ── KPIs rapides ─────────────────────────────────────────────────────
st.markdown("### Vue d'ensemble")
k1, k2, k3, k4 = st.columns(4)

top_waste = summary.iloc[0]
quick_wins = (summary["horizon"] == "quick_win").sum()
total_obs = summary["count"].sum()

k1.metric("Gaspillage dominant", top_waste["waste_label"],
          f"Score moy. {top_waste['priority_mean']:.2f}")
k2.metric("Total observations", f"{total_obs:,}")
k3.metric("Quick Wins identifiés", int(quick_wins))
k4.metric("Score max", f"{top_actions['priority_score'].max():.1f}")

st.markdown("---")

# ── Radar + Bar côte à côte ──────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Score moyen par type de gaspillage")
    fig_bar = px.bar(
        summary,
        x="waste_label",
        y="priority_mean",
        color="waste_label",
        color_discrete_map={row["waste_label"]: row["color"] for _, row in summary.iterrows()},
        labels={"waste_label": "Type", "priority_mean": "Score moyen"},
        height=380,
    )
    fig_bar.add_hline(y=5.0, line_dash="dash", line_color="#E24B4A",
                      annotation_text="Seuil Quick Win (5.0)")
    fig_bar.add_hline(y=2.5, line_dash="dot", line_color="#EF9F27",
                      annotation_text="Seuil 30j (2.5)")
    fig_bar.update_layout(showlegend=False, xaxis_tickangle=-20)
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    st.markdown("#### Fréquence d'observation (% du total)")
    fig_pie = px.pie(
        summary,
        names="waste_label",
        values="pct_of_total",
        color="waste_label",
        color_discrete_map={row["waste_label"]: row["color"] for _, row in summary.iterrows()},
        height=380,
    )
    fig_pie.update_traces(textposition="outside", textinfo="label+percent")
    fig_pie.update_layout(showlegend=False)
    st.plotly_chart(fig_pie, use_container_width=True)

st.markdown("---")

# ── Heatmap poste × gaspillage ───────────────────────────────────────
st.markdown("### Heatmap — Score de priorité par poste")

pivot = compute_timwood_by_workstation(data)
pivot.columns = [TIMWOOD_LABELS.get(c, c) for c in pivot.columns]

fig_heat = px.imshow(
    pivot,
    color_continuous_scale="RdYlGn_r",
    aspect="auto",
    labels={"color": "Score priorité", "x": "Type gaspillage", "y": "Poste"},
    title="Plus le score est élevé, plus l'action est urgente",
    height=350,
)
fig_heat.update_xaxes(side="top")
st.plotly_chart(fig_heat, use_container_width=True)

st.markdown("---")

# ── Top actions ──────────────────────────────────────────────────────
st.markdown("### Top priorités — Actions recommandées")

horizon_icons = {"quick_win": "⚡ Quick Win", "30j": "📅 30 jours", "90j": "🗓️ 90 jours"}
top_actions["Horizon"] = top_actions["horizon"].map(horizon_icons)

display = top_actions[[
    "name", "waste_label", "frequency_score", "impact_score",
    "effort_score", "priority_score", "Horizon", "description"
]].rename(columns={
    "name": "Poste",
    "waste_label": "Gaspillage",
    "frequency_score": "Fréq.",
    "impact_score": "Impact",
    "effort_score": "Effort",
    "priority_score": "Score",
    "description": "Description",
})

st.dataframe(
    display,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Score": st.column_config.ProgressColumn(
            "Score", min_value=0, max_value=25, format="%.2f"
        ),
    },
)

st.markdown("---")

# ── Tendance mensuelle ───────────────────────────────────────────────
st.markdown("### Évolution mensuelle des scores")

selected_wastes = st.multiselect(
    "Filtrer par type",
    options=list(TIMWOOD_LABELS.values()),
    default=list(TIMWOOD_LABELS.values())[:3],
)

trend_filtered = trend[trend["waste_label"].isin(selected_wastes)]

fig_trend = px.line(
    trend_filtered,
    x="month_str",
    y="priority_score",
    color="waste_label",
    markers=True,
    labels={"month_str": "Mois", "priority_score": "Score moyen", "waste_label": "Type"},
    height=360,
)
fig_trend.update_layout(xaxis_tickangle=-30)
st.plotly_chart(fig_trend, use_container_width=True)
