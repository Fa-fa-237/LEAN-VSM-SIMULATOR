"""
Lean VSM Dataset Generator — Grand Groupe Quality
Generates 3 realistic industrial datasets:
  - Chimique (chemical): large batches, long setups, dominant waste: Waiting
  - FMCG: high cadence, overproduction risk, dominant waste: Overproduction
  - Agroalimentaire: DLC constraints, dominant waste: Defects + Inventory
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

SEED = 42
rng = np.random.default_rng(SEED)
OUTPUT_DIR = "/home/claude/datasets"
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ─────────────────────────────────────────────
#  UTILITY HELPERS
# ─────────────────────────────────────────────

def uid(prefix, n):
    return [f"{prefix}-{str(i).zfill(6)}" for i in range(1, n + 1)]

def clamp(arr, lo, hi):
    return np.clip(arr, lo, hi)

def rand_dates(start, end, n):
    delta = (end - start).days
    offsets = rng.integers(0, delta, size=n)
    return [start + timedelta(days=int(o)) for o in offsets]

def lognorm(mean, sigma, n, lo=None, hi=None):
    vals = rng.lognormal(np.log(mean), sigma, n)
    if lo is not None: vals = np.maximum(vals, lo)
    if hi is not None: vals = np.minimum(vals, hi)
    return vals

def trunc_normal(mean, std, lo, hi, n):
    vals = rng.normal(mean, std, n)
    return clamp(vals, lo, hi)


# ─────────────────────────────────────────────
#  SECTOR CONFIGURATIONS
# ─────────────────────────────────────────────

SECTORS = {
    "chimique": {
        "label": "Chimique",
        "n_orders": 820,
        "n_workstations": 6,
        "n_skus": 28,
        "months": 18,
        "shifts_range": (2, 3),
        "oee_mean": 0.71, "oee_std": 0.09,
        "batch_size_mean": 1800, "batch_size_std": 600,
        "lead_time_days_mean": 22, "lead_time_days_std": 6,
        "cycle_time_mean": 95, "cycle_time_std": 28,   # minutes
        "setup_time_mean": 48, "setup_time_std": 18,   # long setups
        "wait_time_mean": 210, "wait_time_std": 90,    # dominant waste W
        "transport_mean": 22, "transport_std": 8,
        "rework_rate": 0.06,
        "defect_rate": 0.04,
        "scrap_rate": 0.018,
        "wip_mean": 420, "wip_std": 180,
        "storage_cost_per_day": 3.20,
        "dominant_wastes": ["W", "I", "T"],            # Waiting dominant
        "product_families": ["Solvants", "Résines", "Acides", "Bases", "Polymères"],
        "workstation_names": [
            "Réacteur_R1", "Filtration_F1", "Distillation_D1",
            "Conditionnement_C1", "Contrôle_QC1", "Expédition_EX1"
        ],
        "defect_categories": ["Contamination", "Hors-spec pH", "Viscosité NOK",
                               "Concentration écart", "Particules"],
        "root_causes": ["Matière première", "Paramètre procédé", "Équipement",
                        "Opérateur", "Environnement"],
    },
    "fmcg": {
        "label": "FMCG",
        "n_orders": 2100,
        "n_workstations": 10,
        "n_skus": 85,
        "months": 12,
        "shifts_range": (3, 3),
        "oee_mean": 0.76, "oee_std": 0.07,
        "batch_size_mean": 4500, "batch_size_std": 1200,
        "lead_time_days_mean": 5, "lead_time_days_std": 2,
        "cycle_time_mean": 12, "cycle_time_std": 4,    # fast cycles
        "setup_time_mean": 18, "setup_time_std": 7,
        "wait_time_mean": 35, "wait_time_std": 18,
        "transport_mean": 8, "transport_std": 3,
        "rework_rate": 0.04,
        "defect_rate": 0.025,
        "scrap_rate": 0.008,
        "wip_mean": 1200, "wip_std": 500,
        "storage_cost_per_day": 0.85,
        "dominant_wastes": ["O", "M", "W"],            # Overproduction dominant
        "product_families": ["Soins_Corps", "Soins_Visage", "Capillaire",
                             "Hygiène", "Nettoyants"],
        "workstation_names": [
            "Mélange_M1", "Mélange_M2", "Remplissage_R1", "Remplissage_R2",
            "Étiquetage_E1", "Étiquetage_E2", "Emballage_PK1", "Emballage_PK2",
            "Contrôle_QC1", "Expédition_EX1"
        ],
        "defect_categories": ["Sous-remplissage", "Sur-remplissage", "Étiquette NOK",
                               "Fuite bouchon", "Couleur hors-spec"],
        "root_causes": ["Réglage machine", "Matière première", "Usure outillage",
                        "Étalonnage", "Humidité"],
    },
    "agroalimentaire": {
        "label": "Agroalimentaire",
        "n_orders": 1250,
        "n_workstations": 8,
        "n_skus": 52,
        "months": 12,
        "shifts_range": (2, 3),
        "oee_mean": 0.68, "oee_std": 0.10,
        "batch_size_mean": 2200, "batch_size_std": 800,
        "lead_time_days_mean": 3, "lead_time_days_std": 1,
        "cycle_time_mean": 22, "cycle_time_std": 8,
        "setup_time_mean": 32, "setup_time_std": 12,
        "wait_time_mean": 55, "wait_time_std": 25,
        "transport_mean": 12, "transport_std": 5,
        "rework_rate": 0.08,
        "defect_rate": 0.055,                          # higher — DLC pressure
        "scrap_rate": 0.035,
        "wip_mean": 650, "wip_std": 280,
        "storage_cost_per_day": 1.40,
        "dominant_wastes": ["D", "I", "O"],            # Defects + Inventory dominant
        "product_families": ["Produits_Laitiers", "Charcuterie", "Légumes_Transformés",
                             "Plats_Cuisinés", "Boulangerie"],
        "workstation_names": [
            "Réception_MP", "Préparation_P1", "Cuisson_C1",
            "Refroidissement_RF1", "Conditionnement_K1", "Conditionnement_K2",
            "Contrôle_QC1", "Expédition_EX1"
        ],
        "defect_categories": ["DLC dépassée", "Corps étranger", "Température rupture",
                               "Poids non-conforme", "Microbiologie NOK"],
        "root_causes": ["Chaîne du froid", "Fournisseur", "Procédé",
                        "Nettoyage insuffisant", "Opérateur"],
    },
}

TIMWOOD_TYPES = ["T", "I", "M", "W", "O1", "O2", "D"]
TIMWOOD_LABELS = {
    "T": "Transport", "I": "Inventory", "M": "Motion",
    "W": "Waiting", "O1": "Overproduction", "O2": "Over-processing", "D": "Defects"
}
OBSERVER_ROLES = ["Lean_Coach", "Responsable_Production", "Opérateur_Senior",
                   "Ingénieur_Procédé", "Consultant_Externe"]
PRIORITY_HORIZONS = ["quick_win", "30j", "90j"]
ACTION_STATUS = ["open", "in_progress", "closed"]


# ─────────────────────────────────────────────
#  TABLE GENERATORS
# ─────────────────────────────────────────────

def gen_workstations(sector_key, cfg):
    n = cfg["n_workstations"]
    names = cfg["workstation_names"]
    ws_ids = uid(f"WS-{sector_key[:3].upper()}", n)

    # OEE with realistic variance — last 2 stations are QC/Expé → higher OEE
    oee = trunc_normal(cfg["oee_mean"], cfg["oee_std"], 0.45, 0.97, n)
    oee[-2:] = trunc_normal(0.88, 0.04, 0.80, 0.97, 2)

    # Available time depends on shifts
    shifts = rng.integers(cfg["shifts_range"][0], cfg["shifts_range"][1] + 1, n)
    available_time = shifts * 420 + rng.normal(0, 20, n)  # 420 min/shift ± variance

    # Takt time target = available / daily demand estimate
    daily_demand = cfg["n_orders"] / (cfg["months"] * 20)
    takt = available_time / (daily_demand + rng.normal(0, 0.5, n))
    takt = clamp(takt, 5, 600)

    # Bottleneck: station with lowest utilisation headroom
    utilisation = clamp(1 / (oee + 0.01), 0.5, 1.5)
    bottleneck = utilisation == utilisation.max()
    # ensure at least 1
    if not bottleneck.any():
        bottleneck[np.argmax(utilisation)] = True

    machine_age = rng.integers(2, 22, n)
    maintenance = clamp(10 - machine_age // 3 + rng.integers(-1, 2, n), 1, 10)

    df = pd.DataFrame({
        "workstation_id": ws_ids,
        "plant_id": f"PLANT-{sector_key[:3].upper()}-001",
        "name": names,
        "sector": cfg["label"],
        "capacity_shifts": shifts.tolist(),
        "available_time_min": np.round(available_time, 1).tolist(),
        "oee_rate": np.round(oee, 3).tolist(),
        "takt_time_target_min": np.round(takt, 2).tolist(),
        "nb_operators": rng.integers(2, 10, n).tolist(),
        "machine_age_years": machine_age.tolist(),
        "maintenance_score": maintenance.tolist(),
        "bottleneck_flag": bottleneck.tolist(),
    })
    return df, ws_ids, names


def gen_production_orders(sector_key, cfg, start_date, end_date):
    n = cfg["n_orders"]
    order_ids = uid(f"ORD-{sector_key[:3].upper()}", n)
    skus = [f"SKU-{sector_key[:3].upper()}-{str(i).zfill(4)}" for i in range(1, cfg["n_skus"] + 1)]

    order_dates = rand_dates(start_date, end_date, n)
    lead_times = clamp(rng.normal(cfg["lead_time_days_mean"], cfg["lead_time_days_std"], n).astype(int), 1, 90)
    due_dates = [order_dates[i] + timedelta(days=int(lead_times[i])) for i in range(n)]

    qty_ordered = clamp(rng.normal(cfg["batch_size_mean"], cfg["batch_size_std"], n).astype(int), 50, 20000)
    # qty_produced: some overproduction (FMCG), some underproduction
    if sector_key == "fmcg":
        prod_ratio = trunc_normal(1.04, 0.06, 0.88, 1.18, n)   # overproduction bias
    elif sector_key == "agroalimentaire":
        prod_ratio = trunc_normal(0.97, 0.07, 0.75, 1.05, n)   # loss from DLC issues
    else:
        prod_ratio = trunc_normal(1.00, 0.05, 0.88, 1.12, n)
    qty_produced = clamp((qty_ordered * prod_ratio).astype(int), 1, 25000)

    families = cfg["product_families"]
    segments = ["Grand_Compte", "Distribution", "Export", "E-commerce", "B2B"]

    df = pd.DataFrame({
        "order_id": order_ids,
        "plant_id": f"PLANT-{sector_key[:3].upper()}-001",
        "sector": cfg["label"],
        "product_family": rng.choice(families, n).tolist(),
        "sku": rng.choice(skus, n).tolist(),
        "qty_ordered": qty_ordered.tolist(),
        "qty_produced": qty_produced.tolist(),
        "order_date": [d.strftime("%Y-%m-%d") for d in order_dates],
        "due_date": [d.strftime("%Y-%m-%d") for d in due_dates],
        "priority_level": rng.integers(1, 6, n).tolist(),
        "customer_segment": rng.choice(segments, n).tolist(),
    })
    return df, order_ids, skus


def gen_process_steps(sector_key, cfg, order_ids, ws_ids):
    rows = []
    step_id_counter = 1
    n_ws = len(ws_ids)

    for order_id in order_ids:
        n_steps = n_ws  # every order passes through all workstations
        for seq, ws_id in enumerate(ws_ids):
            # Cycle time — lognormal for realism
            ct = max(0.5, rng.lognormal(np.log(cfg["cycle_time_mean"]), 0.35))
            # Setup time — higher at start and after family change (simplified: random)
            setup = max(0, rng.lognormal(np.log(cfg["setup_time_mean"]), 0.40))
            # Wait time — heavier before bottleneck station (ws index n_ws//2)
            wait_mult = 1.8 if seq == n_ws // 2 else 1.0
            wait = max(0, rng.lognormal(np.log(cfg["wait_time_mean"] * wait_mult), 0.50))
            # Transport
            transport = max(0, rng.lognormal(np.log(cfg["transport_mean"]), 0.35))
            # Rework
            rework = 0.0
            if rng.random() < cfg["rework_rate"]:
                rework = max(0, rng.lognormal(np.log(ct * 0.8), 0.4))

            is_va = seq not in [0, n_ws - 1]  # reception & expédition are NVA

            # Planned vs actual start — drift increases with WIP
            base_start = datetime(2023, 1, 1) + timedelta(days=int(rng.integers(0, cfg["months"] * 30)))
            drift_min = rng.normal(wait * 0.3, 15)
            actual_start = base_start + timedelta(minutes=float(drift_min))

            rows.append({
                "step_id": f"STEP-{sector_key[:3].upper()}-{str(step_id_counter).zfill(7)}",
                "order_id": order_id,
                "workstation_id": ws_id,
                "step_name": f"Step_{seq+1:02d}",
                "step_sequence": seq + 1,
                "cycle_time_min": round(float(ct), 2),
                "setup_time_min": round(float(setup), 2),
                "wait_time_min": round(float(wait), 2),
                "transport_time_min": round(float(transport), 2),
                "rework_time_min": round(float(rework), 2),
                "is_va": bool(is_va),
                "planned_start": base_start.strftime("%Y-%m-%d %H:%M:%S"),
                "actual_start": actual_start.strftime("%Y-%m-%d %H:%M:%S"),
            })
            step_id_counter += 1

    return pd.DataFrame(rows)


def gen_quality_events(sector_key, cfg, steps_df):
    rows = []
    event_counter = 1
    defect_cats = cfg["defect_categories"]
    root_causes = cfg["root_causes"]
    detection_stages = ["En-ligne", "Post-process", "QC_Final", "Client"]

    for _, step in steps_df.iterrows():
        # Defect event
        if rng.random() < cfg["defect_rate"]:
            qty = rng.integers(1, max(2, int(step["cycle_time_min"] * 2)))
            etype = "defect"
            cost = round(float(qty * rng.uniform(2.5, 45.0)), 2)
            rows.append({
                "event_id": f"QEV-{sector_key[:3].upper()}-{str(event_counter).zfill(7)}",
                "step_id": step["step_id"],
                "order_id": step["order_id"],
                "event_type": etype,
                "defect_category": rng.choice(defect_cats),
                "qty_affected": int(qty),
                "cost_impact_eur": cost,
                "detection_stage": rng.choice(detection_stages),
                "root_cause_code": rng.choice(root_causes),
                "corrective_action": rng.choice(["Retouche", "Mise_au_rebut", "Dérogation", "Réanalyse"]),
                "event_date": step["planned_start"][:10],
            })
            event_counter += 1

        # Scrap event (less frequent)
        if rng.random() < cfg["scrap_rate"]:
            qty = rng.integers(1, max(2, int(step["cycle_time_min"])))
            cost = round(float(qty * rng.uniform(8.0, 120.0)), 2)
            rows.append({
                "event_id": f"QEV-{sector_key[:3].upper()}-{str(event_counter).zfill(7)}",
                "step_id": step["step_id"],
                "order_id": step["order_id"],
                "event_type": "scrap",
                "defect_category": rng.choice(defect_cats),
                "qty_affected": int(qty),
                "cost_impact_eur": cost,
                "detection_stage": rng.choice(detection_stages),
                "root_cause_code": rng.choice(root_causes),
                "corrective_action": "Mise_au_rebut",
                "event_date": step["planned_start"][:10],
            })
            event_counter += 1

    return pd.DataFrame(rows)


def gen_inventory_levels(sector_key, cfg, ws_ids, skus, start_date, n_months):
    rows = []
    inv_counter = 1
    snapshots_per_month = 4  # weekly snapshot

    for ws_id in ws_ids:
        for month in range(n_months):
            for week in range(snapshots_per_month):
                snap_date = start_date + timedelta(days=month * 30 + week * 7)
                # Seasonal WIP variation
                seasonal = 1.0 + 0.15 * np.sin(2 * np.pi * month / 12)
                qty_wip = max(0, int(rng.lognormal(np.log(cfg["wip_mean"] * seasonal), 0.45)))
                qty_fin = max(0, int(qty_wip * rng.uniform(0.1, 0.5)))
                days_cover = round(float(rng.lognormal(np.log(8), 0.5)), 1)
                obso_pct = round(float(rng.beta(1.2, 18) * 100), 2)  # mostly low, rare spikes
                storage_cost = round(float(qty_wip * cfg["storage_cost_per_day"]), 2)

                rows.append({
                    "inventory_id": f"INV-{sector_key[:3].upper()}-{str(inv_counter).zfill(7)}",
                    "workstation_id": ws_id,
                    "sku": rng.choice(skus),
                    "snapshot_date": snap_date.strftime("%Y-%m-%d"),
                    "qty_wip": qty_wip,
                    "qty_finished": qty_fin,
                    "days_cover": min(days_cover, 90.0),
                    "reorder_point": int(qty_wip * rng.uniform(0.15, 0.35)),
                    "obsolescence_pct": obso_pct,
                    "storage_cost_eur": storage_cost,
                })
                inv_counter += 1

    return pd.DataFrame(rows)


def gen_timwood_observations(sector_key, cfg, ws_ids, order_ids, steps_df):
    """
    Realistic TIMWOOD observations: dominant waste types get higher
    frequency & impact scores. Non-dominant types still appear but
    with lower scores — just like real audits.
    """
    rows = []
    obs_counter = 1
    dominant = cfg["dominant_wastes"]

    # Build realistic scoring distributions per waste type
    # dominant: freq 3–5, impact 3–5 | non-dominant: freq 1–3, impact 1–3
    def score(waste, key):
        if waste in dominant:
            return int(rng.integers(3, 6))   # 3–5
        else:
            return int(rng.integers(1, 4))   # 1–3

    # Number of observations: ~3–6 per workstation per month
    n_months = cfg["months"]
    obs_per_ws_month = rng.integers(3, 7, size=(len(ws_ids), n_months))

    start_date = datetime(2023, 1, 1)
    action_counter = [1]

    for ws_idx, ws_id in enumerate(ws_ids):
        for month in range(n_months):
            for _ in range(obs_per_ws_month[ws_idx, month]):
                waste = rng.choice(TIMWOOD_TYPES)
                freq = score(waste, "freq")
                impact = score(waste, "impact")
                # Effort: independent, harder to fix structural wastes
                effort = int(rng.integers(1, 6))
                priority = round(float(freq * impact / effort), 3)

                obs_date = start_date + timedelta(days=month * 30 + int(rng.integers(0, 28)))
                order_id = rng.choice(order_ids)
                action_id = f"ACT-{sector_key[:3].upper()}-{str(action_counter[0]).zfill(6)}"

                rows.append({
                    "obs_id": f"OBS-{sector_key[:3].upper()}-{str(obs_counter).zfill(6)}",
                    "workstation_id": ws_id,
                    "order_id": order_id,
                    "obs_date": obs_date.strftime("%Y-%m-%d"),
                    "waste_type": waste,
                    "waste_label": TIMWOOD_LABELS[waste],
                    "frequency_score": freq,
                    "impact_score": impact,
                    "effort_score": effort,
                    "priority_score": priority,
                    "description": f"{TIMWOOD_LABELS[waste]} observé sur {ws_id} — impact {'élevé' if impact >= 4 else 'modéré' if impact >= 2 else 'faible'}",
                    "observer_role": rng.choice(OBSERVER_ROLES),
                    "action_id": action_id,
                })
                obs_counter += 1
                action_counter[0] += 1

    return pd.DataFrame(rows)


def gen_action_plan(sector_key, timwood_df, steps_df):
    """
    Build action plan from TIMWOOD observations.
    Prioritized by score: quick_win if score≥5, 30j if ≥2.5, else 90j.
    Gain estimates derived from step-level waste times.
    """
    rows = []

    # Aggregate waste time from process steps per workstation
    steps_df["nva_total"] = steps_df["wait_time_min"] + steps_df["transport_time_min"] + steps_df["rework_time_min"]
    nva_by_ws = steps_df.groupby("workstation_id")["nva_total"].mean()

    for _, obs in timwood_df.iterrows():
        ws_id = obs["workstation_id"]
        nva_mean = nva_by_ws.get(ws_id, 30.0)
        prio = obs["priority_score"]

        # Gain estimate: % of NVA recoverable scales with priority
        gain_pct = min(0.5, prio / 25.0 + rng.uniform(0.02, 0.12))
        gain_time = round(float(nva_mean * gain_pct), 2)
        gain_cost = round(float(gain_time * rng.uniform(1.5, 8.5)), 2)
        effort_days = int(rng.integers(1, 30))

        if prio >= 5.0:
            horizon = "quick_win"
        elif prio >= 2.5:
            horizon = "30j"
        else:
            horizon = "90j"

        rows.append({
            "action_id": obs["action_id"],
            "obs_id": obs["obs_id"],
            "workstation_id": ws_id,
            "label": f"Réduire {obs['waste_label']} sur {ws_id}",
            "waste_type": obs["waste_type"],
            "priority_score": prio,
            "gain_time_min": gain_time,
            "gain_cost_eur": gain_cost,
            "effort_days": effort_days,
            "horizon": horizon,
            "status": rng.choice(ACTION_STATUS, p=[0.55, 0.30, 0.15]),
        })

    return pd.DataFrame(rows)


# ─────────────────────────────────────────────
#  MAIN GENERATION LOOP
# ─────────────────────────────────────────────

def generate_sector(sector_key):
    cfg = SECTORS[sector_key]
    label = cfg["label"]
    print(f"\n{'='*55}")
    print(f"  Generating: {label}")
    print(f"{'='*55}")

    start_date = datetime(2023, 1, 1)
    end_date = start_date + timedelta(days=cfg["months"] * 30)
    out = os.path.join(OUTPUT_DIR, sector_key)
    os.makedirs(out, exist_ok=True)

    # 1 — Workstations
    print("  [1/7] workstations...")
    ws_df, ws_ids, ws_names = gen_workstations(sector_key, cfg)
    ws_df.to_csv(f"{out}/workstations.csv", index=False)
    print(f"        → {len(ws_df)} rows")

    # 2 — Production orders
    print("  [2/7] production_orders...")
    ord_df, order_ids, skus = gen_production_orders(sector_key, cfg, start_date, end_date)
    ord_df.to_csv(f"{out}/production_orders.csv", index=False)
    print(f"        → {len(ord_df)} rows")

    # 3 — Process steps
    print("  [3/7] process_steps  (this may take a moment)...")
    steps_df = gen_process_steps(sector_key, cfg, order_ids, ws_ids)
    steps_df.to_csv(f"{out}/process_steps.csv", index=False)
    print(f"        → {len(steps_df)} rows")

    # 4 — Quality events
    print("  [4/7] quality_events...")
    quality_df = gen_quality_events(sector_key, cfg, steps_df)
    quality_df.to_csv(f"{out}/quality_events.csv", index=False)
    print(f"        → {len(quality_df)} rows")

    # 5 — Inventory levels
    print("  [5/7] inventory_levels...")
    inv_df = gen_inventory_levels(sector_key, cfg, ws_ids, skus, start_date, cfg["months"])
    inv_df.to_csv(f"{out}/inventory_levels.csv", index=False)
    print(f"        → {len(inv_df)} rows")

    # 6 — TIMWOOD observations
    print("  [6/7] timwood_observations...")
    timwood_df = gen_timwood_observations(sector_key, cfg, ws_ids, order_ids, steps_df)
    timwood_df.to_csv(f"{out}/timwood_observations.csv", index=False)
    print(f"        → {len(timwood_df)} rows")

    # 7 — Action plan
    print("  [7/7] action_plan...")
    action_df = gen_action_plan(sector_key, timwood_df, steps_df)
    action_df.to_csv(f"{out}/action_plan.csv", index=False)
    print(f"        → {len(action_df)} rows")

    # Quick VSM KPIs for validation
    total_lt = steps_df.groupby("order_id").apply(
        lambda g: g["cycle_time_min"].sum() + g["wait_time_min"].sum() +
                  g["transport_time_min"].sum() + g["setup_time_min"].sum(),
        include_groups=False
    ).mean()
    va_time = steps_df[steps_df["is_va"]]["cycle_time_min"].mean()
    nva_time = (steps_df["wait_time_min"] + steps_df["transport_time_min"] + steps_df["rework_time_min"]).mean()
    va_ratio = va_time / (va_time + nva_time) * 100

    print(f"\n  ── VSM KPIs ──────────────────────────────")
    print(f"     Lead time moyen      : {total_lt/60:.1f} h")
    print(f"     VA ratio             : {va_ratio:.1f}%")
    print(f"     NVA moy/step         : {nva_time:.1f} min")
    print(f"     Qualité events       : {len(quality_df)}")
    print(f"     Actions quick_win    : {(action_df['horizon']=='quick_win').sum()}")
    print(f"     Actions 30j          : {(action_df['horizon']=='30j').sum()}")

    return {
        "sector": label,
        "tables": {
            "workstations": ws_df,
            "production_orders": ord_df,
            "process_steps": steps_df,
            "quality_events": quality_df,
            "inventory_levels": inv_df,
            "timwood_observations": timwood_df,
            "action_plan": action_df,
        }
    }


if __name__ == "__main__":
    results = {}
    for key in SECTORS:
        results[key] = generate_sector(key)

    print("\n\n" + "="*55)
    print("  ALL DATASETS GENERATED")
    print("="*55)
    print(f"  Output dir: {OUTPUT_DIR}")
    for key, res in results.items():
        total_rows = sum(len(df) for df in res["tables"].values())
        print(f"  {res['sector']:20s} → {total_rows:>7,} total rows across 7 tables")
    print()
