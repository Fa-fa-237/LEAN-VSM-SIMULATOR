"""
Chargement et validation des données CSV par secteur.
Supporte les données incluses et les uploads utilisateur.
"""

import pandas as pd
import os
from config import SECTORS, REQUIRED_FILES


def load_sector(sector_key: str) -> dict[str, pd.DataFrame]:
    """
    Charge les 7 tables CSV d'un secteur.
    Retourne un dict {nom_table: DataFrame}.
    """
    cfg = SECTORS.get(sector_key)
    if cfg is None:
        raise ValueError(f"Secteur inconnu : {sector_key}")

    data = {}
    for fname in REQUIRED_FILES:
        path = os.path.join(cfg["path"], fname)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Fichier manquant : {path}")
        table_name = fname.replace(".csv", "")
        data[table_name] = pd.read_csv(path)

    _parse_dates(data)
    return data


def load_uploaded_files(uploaded: dict) -> dict[str, pd.DataFrame]:
    """
    Charge les fichiers uploadés via Streamlit.
    uploaded = {nom_table: UploadedFile}
    """
    data = {}
    for name, file_obj in uploaded.items():
        data[name] = pd.read_csv(file_obj)
    _parse_dates(data)
    return data


def validate_schema(data: dict[str, pd.DataFrame]) -> list[str]:
    """
    Vérifie que les colonnes obligatoires sont présentes.
    Retourne une liste d'erreurs (vide si OK).
    """
    required_cols = {
        "workstations": ["workstation_id", "oee_rate", "bottleneck_flag", "available_time_min"],
        "production_orders": ["order_id", "qty_ordered", "qty_produced", "order_date"],
        "process_steps": ["step_id", "order_id", "workstation_id", "cycle_time_min",
                          "wait_time_min", "transport_time_min", "rework_time_min", "is_va"],
        "quality_events": ["event_id", "step_id", "event_type", "cost_impact_eur"],
        "inventory_levels": ["inventory_id", "workstation_id", "qty_wip", "storage_cost_eur"],
        "timwood_observations": ["obs_id", "workstation_id", "waste_type",
                                  "frequency_score", "impact_score", "effort_score", "priority_score"],
        "action_plan": ["action_id", "waste_type", "priority_score", "horizon", "status"],
    }

    errors = []
    for table, cols in required_cols.items():
        if table not in data:
            errors.append(f"Table manquante : {table}")
            continue
        missing = [c for c in cols if c not in data[table].columns]
        if missing:
            errors.append(f"{table} — colonnes manquantes : {', '.join(missing)}")

    return errors


def _parse_dates(data: dict[str, pd.DataFrame]) -> None:
    """Convertit les colonnes de date en datetime en place."""
    date_cols = {
        "production_orders": ["order_date", "due_date"],
        "process_steps": ["planned_start", "actual_start"],
        "inventory_levels": ["snapshot_date"],
        "timwood_observations": ["obs_date"],
        "quality_events": ["event_date"],
    }
    for table, cols in date_cols.items():
        if table in data:
            for col in cols:
                if col in data[table].columns:
                    data[table][col] = pd.to_datetime(data[table][col], errors="coerce")


def get_date_range(data: dict[str, pd.DataFrame]) -> tuple:
    """Retourne (date_min, date_max) des ordres de production."""
    orders = data.get("production_orders", pd.DataFrame())
    if orders.empty or "order_date" not in orders.columns:
        return None, None
    return orders["order_date"].min(), orders["order_date"].max()
