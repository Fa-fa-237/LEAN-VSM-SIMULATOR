"""
VSM État cible — simulation des gains après actions Lean.
"""

import pandas as pd
import numpy as np
from config import (
    TARGET_WAIT_REDUCTION, TARGET_TRANSPORT_REDUCTION,
    TARGET_REWORK_REDUCTION, TARGET_OEE_GAIN, TARGET_SETUP_REDUCTION
)


def compute_target_state(data: dict, custom_params: dict = None) -> dict:
    """
    Calcule l'état cible VSM avec les hypothèses de gains.
    custom_params permet de surcharger les valeurs par défaut de config.py.
    """
    params = {
        "wait_reduction": TARGET_WAIT_REDUCTION,
        "transport_reduction": TARGET_TRANSPORT_REDUCTION,
        "rework_reduction": TARGET_REWORK_REDUCTION,
        "oee_gain": TARGET_OEE_GAIN,
        "setup_reduction": TARGET_SETUP_REDUCTION,
    }
    if custom_params:
        params.update(custom_params)

    steps = data["process_steps"]
    ws = data["workstations"]

    # État actuel
    current = _aggregate_times(steps)

    # État cible
    target_wait = current["wait_total"] * (1 - params["wait_reduction"])
    target_transport = current["transport_total"] * (1 - params["transport_reduction"])
    target_rework = current["rework_total"] * (1 - params["rework_reduction"])
    target_setup = current["setup_total"] * (1 - params["setup_reduction"])

    # Lead time cible
    current_lt = current["va_total"] + current["wait_total"] + current["transport_total"] + current["rework_total"] + current["setup_total"]
    target_lt = current["va_total"] + target_wait + target_transport + target_rework + target_setup

    # VA ratio cible
    target_va_ratio = current["va_total"] / target_lt if target_lt > 0 else 0

    # OEE cible sur goulet
    bottleneck_ws = ws[ws["bottleneck_flag"] == True]
    current_oee = ws["oee_rate"].mean()
    target_oee = min(0.95, current_oee + params["oee_gain"])

    # Gains financiers estimés (coût inventory)
    inventory = data.get("inventory_levels", pd.DataFrame())
    current_storage_cost = inventory["storage_cost_eur"].sum() if not inventory.empty else 0
    target_storage_cost = current_storage_cost * (1 - params["wait_reduction"] * 0.6)
    storage_saving = current_storage_cost - target_storage_cost

    # Gains qualité
    quality = data.get("quality_events", pd.DataFrame())
    current_quality_cost = quality["cost_impact_eur"].sum() if not quality.empty else 0
    target_quality_cost = current_quality_cost * (1 - params["rework_reduction"])
    quality_saving = current_quality_cost - target_quality_cost

    return {
        "current": {
            "lead_time_h": current_lt / 60,
            "va_ratio_pct": current["va_ratio"] * 100,
            "wait_min": current["wait_total"],
            "transport_min": current["transport_total"],
            "rework_min": current["rework_total"],
            "setup_min": current["setup_total"],
            "oee_pct": current_oee * 100,
            "storage_cost_eur": current_storage_cost,
            "quality_cost_eur": current_quality_cost,
        },
        "target": {
            "lead_time_h": target_lt / 60,
            "va_ratio_pct": target_va_ratio * 100,
            "wait_min": target_wait,
            "transport_min": target_transport,
            "rework_min": target_rework,
            "setup_min": target_setup,
            "oee_pct": target_oee * 100,
            "storage_cost_eur": target_storage_cost,
            "quality_cost_eur": target_quality_cost,
        },
        "gains": {
            "lead_time_reduction_h": (current_lt - target_lt) / 60,
            "lead_time_reduction_pct": (current_lt - target_lt) / current_lt * 100,
            "va_ratio_gain_pts": (target_va_ratio - current["va_ratio"]) * 100,
            "oee_gain_pts": (target_oee - current_oee) * 100,
            "storage_saving_eur": storage_saving,
            "quality_saving_eur": quality_saving,
            "total_saving_eur": storage_saving + quality_saving,
        },
        "params_used": params,
    }


def compute_target_by_workstation(data: dict, params: dict = None) -> pd.DataFrame:
    """État cible détaillé par poste."""
    steps = data["process_steps"]
    ws = data["workstations"][["workstation_id", "name", "oee_rate", "bottleneck_flag"]]

    p = {
        "wait_reduction": TARGET_WAIT_REDUCTION,
        "transport_reduction": TARGET_TRANSPORT_REDUCTION,
        "rework_reduction": TARGET_REWORK_REDUCTION,
        "oee_gain": TARGET_OEE_GAIN,
    }
    if params:
        p.update(params)

    by_ws = steps.groupby("workstation_id").agg(
        ct_mean=("cycle_time_min", "mean"),
        wait_mean=("wait_time_min", "mean"),
        transport_mean=("transport_time_min", "mean"),
        rework_mean=("rework_time_min", "mean"),
    ).reset_index()

    by_ws["wait_target"] = by_ws["wait_mean"] * (1 - p["wait_reduction"])
    by_ws["transport_target"] = by_ws["transport_mean"] * (1 - p["transport_reduction"])
    by_ws["rework_target"] = by_ws["rework_mean"] * (1 - p["rework_reduction"])

    by_ws["lt_current"] = by_ws["ct_mean"] + by_ws["wait_mean"] + by_ws["transport_mean"] + by_ws["rework_mean"]
    by_ws["lt_target"] = by_ws["ct_mean"] + by_ws["wait_target"] + by_ws["transport_target"] + by_ws["rework_target"]
    by_ws["lt_gain_min"] = by_ws["lt_current"] - by_ws["lt_target"]
    by_ws["lt_gain_pct"] = by_ws["lt_gain_min"] / by_ws["lt_current"] * 100

    return by_ws.merge(ws, on="workstation_id", how="left").sort_values("lt_gain_min", ascending=False)


def _aggregate_times(steps: pd.DataFrame) -> dict:
    va = steps[steps["is_va"] == True]["cycle_time_min"].sum()
    nva_wait = steps["wait_time_min"].sum()
    nva_transport = steps["transport_time_min"].sum()
    nva_rework = steps["rework_time_min"].sum()
    setup = steps["setup_time_min"].sum()
    total = va + nva_wait + nva_transport + nva_rework + setup

    return {
        "va_total": va,
        "wait_total": nva_wait,
        "transport_total": nva_transport,
        "rework_total": nva_rework,
        "setup_total": setup,
        "total": total,
        "va_ratio": va / total if total > 0 else 0,
    }
