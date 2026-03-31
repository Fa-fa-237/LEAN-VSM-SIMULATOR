"""
Moteur VSM — calculs lead time, VA ratio, flux, état actuel.
"""

import pandas as pd
import numpy as np
from config import VA_RATIO_BENCHMARK, OEE_WARNING, OEE_WORLD_CLASS


def compute_vsm_kpis(data: dict) -> dict:
    """KPIs globaux pour le dashboard d'accueil."""
    steps = data["process_steps"]
    ws = data["workstations"]
    actions = data["action_plan"]

    lead_time_h = _mean_lead_time_hours(steps)
    va_ratio = _va_ratio(steps)
    oee_mean = ws["oee_rate"].mean()
    bottleneck = ws[ws["bottleneck_flag"] == True]["name"].iloc[0] if ws["bottleneck_flag"].any() else "—"
    quick_wins = (actions["horizon"] == "quick_win").sum()

    return {
        "lead_time_h": lead_time_h,
        "va_ratio_pct": va_ratio * 100,
        "oee_mean_pct": oee_mean * 100,
        "bottleneck_name": bottleneck,
        "quick_wins": int(quick_wins),
    }


def compute_vsm_current_state(data: dict) -> dict:
    """
    VSM état actuel complet.
    Retourne toutes les métriques nécessaires à la page VSM.
    """
    steps = data["process_steps"]
    ws = data["workstations"]
    orders = data["production_orders"]
    quality = data["quality_events"]

    # Lead time par ordre
    lt_by_order = _lead_time_by_order(steps)

    # Décomposition du temps par poste
    by_ws = steps.groupby("workstation_id").agg(
        cycle_time_mean=("cycle_time_min", "mean"),
        setup_time_mean=("setup_time_min", "mean"),
        wait_time_mean=("wait_time_min", "mean"),
        transport_time_mean=("transport_time_min", "mean"),
        rework_time_mean=("rework_time_min", "mean"),
        steps_count=("step_id", "count"),
    ).reset_index()

    by_ws["nva_total"] = (
        by_ws["wait_time_mean"]
        + by_ws["transport_time_mean"]
        + by_ws["rework_time_mean"]
    )
    by_ws["total_time"] = by_ws["cycle_time_mean"] + by_ws["setup_time_mean"] + by_ws["nva_total"]
    by_ws["va_ratio"] = by_ws["cycle_time_mean"] / by_ws["total_time"].replace(0, np.nan)

    # Jointure avec infos workstations
    by_ws = by_ws.merge(
        ws[["workstation_id", "name", "oee_rate", "bottleneck_flag",
            "available_time_min", "nb_operators", "takt_time_target_min"]],
        on="workstation_id", how="left"
    )

    # Utilisation par poste (cycle time / takt time)
    by_ws["utilisation"] = (
        by_ws["cycle_time_mean"] / by_ws["takt_time_target_min"].replace(0, np.nan)
    ).clip(0, 1.5)

    # Qualité par poste
    quality_by_step = quality.merge(
        steps[["step_id", "workstation_id"]], on="step_id", how="left"
    )
    cost_by_ws = quality_by_step.groupby("workstation_id")["cost_impact_eur"].sum().reset_index()
    cost_by_ws.columns = ["workstation_id", "quality_cost_eur"]
    by_ws = by_ws.merge(cost_by_ws, on="workstation_id", how="left")
    by_ws["quality_cost_eur"] = by_ws["quality_cost_eur"].fillna(0)

    # KPIs globaux
    total_lt_h = lt_by_order.mean() / 60
    va_ratio_global = _va_ratio(steps)
    nva_pct = 1 - va_ratio_global

    return {
        "by_workstation": by_ws,
        "lead_time_distribution": lt_by_order / 60,  # en heures
        "lead_time_mean_h": total_lt_h,
        "lead_time_p50_h": lt_by_order.median() / 60,
        "lead_time_p90_h": lt_by_order.quantile(0.9) / 60,
        "va_ratio_pct": va_ratio_global * 100,
        "nva_ratio_pct": nva_pct * 100,
        "va_benchmark_pct": VA_RATIO_BENCHMARK * 100,
        "total_orders": len(orders),
        "otd_rate": _on_time_delivery(orders),
    }


def compute_flow_matrix(data: dict) -> pd.DataFrame:
    """
    Matrice de flux entre postes (volume de steps par transition).
    Utilisée pour la représentation VSM en diagramme de flux.
    """
    steps = data["process_steps"].sort_values(["order_id", "step_sequence"])

    transitions = []
    for _, group in steps.groupby("order_id"):
        ws_seq = group["workstation_id"].tolist()
        for i in range(len(ws_seq) - 1):
            transitions.append({"from_ws": ws_seq[i], "to_ws": ws_seq[i + 1]})

    if not transitions:
        return pd.DataFrame()

    flow_df = pd.DataFrame(transitions)
    matrix = flow_df.groupby(["from_ws", "to_ws"]).size().reset_index(name="volume")

    # Merge noms
    ws_names = data["workstations"][["workstation_id", "name"]].set_index("workstation_id")["name"]
    matrix["from_name"] = matrix["from_ws"].map(ws_names)
    matrix["to_name"] = matrix["to_ws"].map(ws_names)

    return matrix


# ── Fonctions internes ───────────────────────────────────────────────

def _lead_time_by_order(steps: pd.DataFrame) -> pd.Series:
    return steps.groupby("order_id").apply(
        lambda g: g["cycle_time_min"].sum()
                  + g["wait_time_min"].sum()
                  + g["transport_time_min"].sum()
                  + g["setup_time_min"].sum(),
        include_groups=False
    )


def _mean_lead_time_hours(steps: pd.DataFrame) -> float:
    return _lead_time_by_order(steps).mean() / 60


def _va_ratio(steps: pd.DataFrame) -> float:
    va_time = steps[steps["is_va"] == True]["cycle_time_min"].sum()
    nva_time = (
        steps["wait_time_min"].sum()
        + steps["transport_time_min"].sum()
        + steps["rework_time_min"].sum()
    )
    total = va_time + nva_time
    return va_time / total if total > 0 else 0.0


def _on_time_delivery(orders: pd.DataFrame) -> float:
    """Taux de livraison à l'heure (si colonnes disponibles)."""
    if "order_date" not in orders.columns or "due_date" not in orders.columns:
        return None
    on_time = (orders["order_date"] <= orders["due_date"]).sum()
    return on_time / len(orders) * 100
