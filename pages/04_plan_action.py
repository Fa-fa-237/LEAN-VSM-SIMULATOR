"""
Page 4 — Plan d'action priorisé
Filtres · Tableau interactif · Suivi statuts · Export PDF
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from config import SECTORS, TIMWOOD_LABELS, TIMWOOD_COLORS
from modules.data_loader import load_sector
from modules.timwood_scorer import get_top_actions

st.set_page_config(page_title="Plan d'action", page_icon="📋", layout="wide")

st.title("📋 Plan d'action priorisé")
st.markdown("Actions classées par score de priorité, filtrables par horizon et type de gaspillage.")

sector_key = st.sidebar.selectbox(
    "Secteur",
    options=list(SECTORS.keys()),
    format_func=lambda k: SECTORS[k]["label"],
)

@st.cache_data
def get_data(key):
    return load_sector(key)

data = get_data(sector_key)
actions = data["action_plan"].copy()
ws = data["workstations"][["workstation_id", "name"]]
obs = data["timwood_observations"][["obs_id", "workstation_id", "description", "obs_date"]]

# Enrichissement
actions = actions.merge(obs, on="obs_id", how="left")
actions = actions.merge(ws, on="workstation_id", how="left")
actions["waste_label"] = actions["waste_type"].map(TIMWOOD_LABELS)

# ── Filtres sidebar ───────────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.markdown("### Filtres")

horizons = st.sidebar.multiselect(
    "Horizon",
    options=["quick_win", "30j", "90j"],
    default=["quick_win", "30j"],
    format_func=lambda x: {"quick_win": "⚡ Quick Win", "30j": "📅 30 jours", "90j": "🗓️ 90 jours"}[x],
)

waste_types = st.sidebar.multiselect(
    "Type de gaspillage",
    options=list(TIMWOOD_LABELS.keys()),
    default=list(TIMWOOD_LABELS.keys()),
    format_func=lambda x: TIMWOOD_LABELS[x],
)

statuses = st.sidebar.multiselect(
    "Statut",
    options=["open", "in_progress", "closed"],
    default=["open", "in_progress"],
    format_func=lambda x: {"open": "Ouvert", "in_progress": "En cours", "closed": "Clôturé"}[x],
)

min_score = st.sidebar.slider("Score minimum", 0.0, 25.0, 0.0, step=0.5)

# ── Application filtres ───────────────────────────────────────────────
filtered = actions[
    (actions["horizon"].isin(horizons)) &
    (actions["waste_type"].isin(waste_types)) &
    (actions["status"].isin(statuses)) &
    (actions["priority_score"] >= min_score)
].sort_values("priority_score", ascending=False)

# ── KPIs filtrage ─────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Actions filtrées", len(filtered))
k2.metric("Gain temps total", f"{filtered['gain_time_min'].sum():,.0f} min")
k3.metric("Gain coût total", f"{filtered['gain_cost_eur'].sum():,.0f} €")
k4.metric("Effort total", f"{filtered['effort_days'].sum()} j·h")

st.markdown("---")

# ── Graphe priorité par poste ─────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Actions par horizon")
    horizon_counts = filtered["horizon"].value_counts().reset_index()
    horizon_counts.columns = ["Horizon", "Nb actions"]
    horizon_counts["Horizon"] = horizon_counts["Horizon"].map(
        {"quick_win": "⚡ Quick Win", "30j": "📅 30j", "90j": "🗓️ 90j"}
    )
    fig1 = px.bar(
        horizon_counts, x="Horizon", y="Nb actions",
        color="Horizon",
        color_discrete_sequence=["#E24B4A", "#EF9F27", "#888780"],
        height=300,
    )
    fig1.update_layout(showlegend=False)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.markdown("#### Gain estimé par type de gaspillage")
    gain_by_type = (
        filtered.groupby("waste_label")["gain_cost_eur"]
        .sum()
        .reset_index()
        .sort_values("gain_cost_eur", ascending=True)
    )
    fig2 = px.bar(
        gain_by_type, x="gain_cost_eur", y="waste_label",
        orientation="h",
        labels={"gain_cost_eur": "Gain estimé (€)", "waste_label": ""},
        color="waste_label",
        color_discrete_sequence=list(TIMWOOD_COLORS.values()),
        height=300,
    )
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ── Tableau principal ─────────────────────────────────────────────────
st.markdown("#### Tableau des actions")

horizon_icon = {"quick_win": "⚡", "30j": "📅", "90j": "🗓️"}
status_label = {"open": "Ouvert", "in_progress": "En cours", "closed": "Clôturé"}

display = filtered[[
    "name", "waste_label", "priority_score",
    "horizon", "gain_time_min", "gain_cost_eur",
    "effort_days", "status", "label"
]].copy()

display["horizon"] = display["horizon"].map(lambda x: f"{horizon_icon.get(x,'')} {x}")
display["status"] = display["status"].map(status_label)
display = display.rename(columns={
    "name": "Poste",
    "waste_label": "Gaspillage",
    "priority_score": "Score",
    "horizon": "Horizon",
    "gain_time_min": "Gain (min)",
    "gain_cost_eur": "Gain (€)",
    "effort_days": "Effort (j)",
    "status": "Statut",
    "label": "Action",
})
display["Gain (min)"] = display["Gain (min)"].round(1)
display["Gain (€)"] = display["Gain (€)"].round(0).astype(int)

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

# ── Export PDF ────────────────────────────────────────────────────────
st.markdown("#### Export du rapport")

col_exp1, col_exp2 = st.columns([1, 3])
with col_exp1:
    if st.button("📄 Générer rapport PDF", type="primary"):
        try:
            from modules.report_pdf import generate_report
            pdf_path = generate_report(data, filtered, sector_key)
            with open(pdf_path, "rb") as f:
                st.download_button(
                    label="⬇️ Télécharger le PDF",
                    data=f.read(),
                    file_name=f"diagnostic_lean_{sector_key}.pdf",
                    mime="application/pdf",
                )
        except ImportError:
            st.info("Module report_pdf non disponible. Installez reportlab.")
        except Exception as e:
            st.error(f"Erreur génération PDF : {e}")

with col_exp2:
    # Export CSV direct
    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Exporter en CSV",
        data=csv_data,
        file_name=f"plan_action_{sector_key}.csv",
        mime="text/csv",
    )
