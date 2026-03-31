"""
Scoring et analyse des 7 gaspillages TIMWOOD.
Priorité = Fréquence × Impact / Effort
"""

import pandas as pd
import numpy as np
from config import TIMWOOD_LABELS, TIMWOOD_COLORS, PRIORITY_THRESHOLDS


def compute_timwood_summary(data: dict) -> pd.DataFrame:
    """
    Synthèse TIMWOOD : score moyen, fréquence, distribution par type.
    Retourne un DataFrame trié par priorité décroissante.
    """
    obs = data["timwood_observations"].copy()

    summary = obs.groupby("waste_type").agg(
        count=("obs_id", "count"),
        freq_mean=("frequency_score", "mean"),
        impact_mean=("impact_score", "mean"),
        effort_mean=("effort_score", "mean"),
        priority_mean=("priority_score", "mean"),
        priority_max=("priority_score", "max"),
    ).reset_index()

    summary["waste_label"] = summary["waste_type"].map(TIMWOOD_LABELS)
    summary["color"] = summary["waste_type"].map(TIMWOOD_COLORS)
    summary["pct_of_total"] = summary["count"] / summary["count"].sum() * 100
    summary["horizon"] = summary["priority_mean"].apply(_score_to_horizon)

    return summary.sort_values("priority_mean", ascending=False).reset_index(drop=True)


def compute_timwood_by_workstation(data: dict) -> pd.DataFrame:
    """
    Heatmap TIMWOOD : score par type × poste.
    Retourne un DataFrame pivot (workstation × waste_type).
    """
    obs = data["timwood_observations"]
    ws = data["workstations"][["workstation_id", "name"]]

    merged = obs.merge(ws, on="workstation_id", how="left")

    pivot = merged.pivot_table(
        index="name",
        columns="waste_type",
        values="priority_score",
        aggfunc="mean",
    ).fillna(0)

    # Ordonner les colonnes dans l'ordre TIMWOOD
    ordered_cols = [t for t in TIMWOOD_LABELS.keys() if t in pivot.columns]
    return pivot[ordered_cols]


def get_top_actions(data: dict, n: int = 10) -> pd.DataFrame:
    """
    Top N observations TIMWOOD par score de priorité.
    Enrichies avec le nom du poste.
    """
    obs = data["timwood_observations"].copy()
    ws = data["workstations"][["workstation_id", "name"]]

    merged = obs.merge(ws, on="workstation_id", how="left")
    merged["waste_label"] = merged["waste_type"].map(TIMWOOD_LABELS)
    merged["horizon"] = merged["priority_score"].apply(_score_to_horizon)

    return (
        merged
        .sort_values("priority_score", ascending=False)
        .head(n)
        [["obs_id", "name", "waste_type", "waste_label",
          "frequency_score", "impact_score", "effort_score",
          "priority_score", "horizon", "description", "obs_date"]]
        .reset_index(drop=True)
    )


def compute_waste_trend(data: dict) -> pd.DataFrame:
    """
    Évolution mensuelle du score moyen TIMWOOD.
    Utile pour suivre l'impact des actions dans le temps.
    """
    obs = data["timwood_observations"].copy()
    obs["obs_date"] = pd.to_datetime(obs["obs_date"], errors="coerce")
    obs["month"] = obs["obs_date"].dt.to_period("M")

    trend = obs.groupby(["month", "waste_type"])["priority_score"].mean().reset_index()
    trend["waste_label"] = trend["waste_type"].map(TIMWOOD_LABELS)
    trend["month_str"] = trend["month"].astype(str)

    return trend


def score_formula_explanation() -> str:
    return (
        "**Priority Score = Fréquence (1–5) × Impact (1–5) / Effort (1–5)**\n\n"
        "- Score ≥ 5.0 → ⚡ Quick Win (action immédiate)\n"
        "- Score ≥ 2.5 → 📅 30 jours\n"
        "- Score < 2.5 → 🗓️ 90 jours\n"
    )


def _score_to_horizon(score: float) -> str:
    if score >= PRIORITY_THRESHOLDS["quick_win"]:
        return "quick_win"
    elif score >= PRIORITY_THRESHOLDS["30j"]:
        return "30j"
    return "90j"
