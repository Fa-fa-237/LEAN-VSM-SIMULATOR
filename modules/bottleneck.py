"""
Détection et analyse des goulets d'étranglement (contraintes VSM).
Basé sur OEE, utilisation et temps d'attente aval.
"""

import pandas as pd
import numpy as np


def detect_bottlenecks(data: dict) -> pd.DataFrame:
    """
    Identifie et classe les goulets par score composite.
    Score = (1/OEE) × utilisation × wait_aval_normalisé
    """
    steps = data["process_steps"]
    ws = data["workstations"].copy()

    # Temps de cycle moyen par poste
    ct_mean = steps.groupby("workstation_id")["cycle_time_min"].mean()
    # Temps d'attente moyen aval (wait après ce poste)
    wait_mean = steps.groupby("workstation_id")["wait_time_min"].mean()
    # Taux de retouche par poste
    rework_rate = (
        steps.groupby("workstation_id")["rework_time_min"]
        .apply(lambda x: (x > 0).mean())
    )

    ws = ws.merge(ct_mean.rename("ct_mean"), on="workstation_id", how="left")
    ws = ws.merge(wait_mean.rename("wait_aval_mean"), on="workstation_id", how="left")
    ws = ws.merge(rework_rate.rename("rework_rate"), on="workstation_id", how="left")

    # Utilisation = cycle time / takt time
    ws["utilisation"] = (
        ws["ct_mean"] / ws["takt_time_target_min"].replace(0, np.nan)
    ).clip(0, 2.0)

    # Score composite goulet (normalisé 0–100)
    ws["oee_stress"] = 1 / ws["oee_rate"].replace(0, np.nan)
    ws["wait_norm"] = ws["wait_aval_mean"] / ws["wait_aval_mean"].max()

    ws["bottleneck_score"] = (
        0.4 * (ws["utilisation"] / ws["utilisation"].max()) +
        0.35 * (ws["oee_stress"] / ws["oee_stress"].max()) +
        0.25 * ws["wait_norm"]
    ) * 100

    ws["bottleneck_score"] = ws["bottleneck_score"].round(1)
    ws["bottleneck_rank"] = ws["bottleneck_score"].rank(ascending=False).astype(int)

    return ws.sort_values("bottleneck_score", ascending=False).reset_index(drop=True)


def get_bottleneck_impact(data: dict, workstation_id: str) -> dict:
    """
    Impact quantifié d'un goulet sur le flux global.
    """
    steps = data["process_steps"]
    ws_steps = steps[steps["workstation_id"] == workstation_id]

    if ws_steps.empty:
        return {}

    # Ordres bloqués à ce poste
    blocked_orders = ws_steps["order_id"].nunique()
    total_orders = steps["order_id"].nunique()

    # Temps d'attente généré
    wait_generated = ws_steps["wait_time_min"].sum()
    wait_per_order = ws_steps["wait_time_min"].mean()

    # Coût qualité sur ce poste
    quality = data.get("quality_events", pd.DataFrame())
    if not quality.empty and "step_id" in quality.columns:
        ws_step_ids = ws_steps["step_id"].tolist()
        quality_cost = quality[quality["step_id"].isin(ws_step_ids)]["cost_impact_eur"].sum()
    else:
        quality_cost = 0.0

    return {
        "blocked_orders": blocked_orders,
        "pct_of_total_orders": blocked_orders / total_orders * 100,
        "wait_generated_h": wait_generated / 60,
        "wait_per_order_min": wait_per_order,
        "quality_cost_eur": quality_cost,
    }


def simulate_bottleneck_resolution(data: dict, workstation_id: str,
                                    oee_gain: float = 0.12) -> dict:
    """
    Simule l'impact d'une amélioration OEE sur le goulet.
    oee_gain : gain absolu d'OEE (ex: 0.12 = +12 points)
    """
    ws = data["workstations"]
    current_oee = ws[ws["workstation_id"] == workstation_id]["oee_rate"].values
    if len(current_oee) == 0:
        return {}

    current_oee = current_oee[0]
    new_oee = min(0.97, current_oee + oee_gain)

    steps = data["process_steps"]
    ws_steps = steps[steps["workstation_id"] == workstation_id]
    avg_wait = ws_steps["wait_time_min"].mean()

    # Réduction d'attente proportionnelle au gain OEE
    wait_reduction_pct = oee_gain / current_oee
    new_wait = avg_wait * (1 - wait_reduction_pct)
    wait_saved_h = (avg_wait - new_wait) * ws_steps["order_id"].nunique() / 60

    return {
        "current_oee_pct": current_oee * 100,
        "new_oee_pct": new_oee * 100,
        "oee_gain_pts": oee_gain * 100,
        "wait_reduction_pct": wait_reduction_pct * 100,
        "wait_saved_h": wait_saved_h,
    }
