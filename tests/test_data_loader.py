"""Tests unitaires — data_loader.py"""

import pytest
import pandas as pd
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.data_loader import validate_schema, _parse_dates


@pytest.fixture
def valid_data():
    return {
        "workstations": pd.DataFrame({
            "workstation_id": ["WS-001"],
            "oee_rate": [0.75],
            "bottleneck_flag": [True],
            "available_time_min": [840.0],
        }),
        "production_orders": pd.DataFrame({
            "order_id": ["ORD-001"],
            "qty_ordered": [100],
            "qty_produced": [98],
            "order_date": ["2023-01-01"],
        }),
        "process_steps": pd.DataFrame({
            "step_id": ["S-001"],
            "order_id": ["ORD-001"],
            "workstation_id": ["WS-001"],
            "cycle_time_min": [10.0],
            "wait_time_min": [20.0],
            "transport_time_min": [5.0],
            "rework_time_min": [0.0],
            "is_va": [True],
        }),
        "quality_events": pd.DataFrame({
            "event_id": ["QEV-001"],
            "step_id": ["S-001"],
            "event_type": ["defect"],
            "cost_impact_eur": [50.0],
        }),
        "inventory_levels": pd.DataFrame({
            "inventory_id": ["INV-001"],
            "workstation_id": ["WS-001"],
            "qty_wip": [100],
            "storage_cost_eur": [80.0],
        }),
        "timwood_observations": pd.DataFrame({
            "obs_id": ["OBS-001"],
            "workstation_id": ["WS-001"],
            "waste_type": ["W"],
            "frequency_score": [4],
            "impact_score": [5],
            "effort_score": [2],
            "priority_score": [10.0],
        }),
        "action_plan": pd.DataFrame({
            "action_id": ["ACT-001"],
            "waste_type": ["W"],
            "priority_score": [10.0],
            "horizon": ["quick_win"],
            "status": ["open"],
        }),
    }


def test_valid_schema_no_errors(valid_data):
    errors = validate_schema(valid_data)
    assert errors == [], f"Erreurs inattendues : {errors}"


def test_missing_table_detected(valid_data):
    del valid_data["workstations"]
    errors = validate_schema(valid_data)
    assert any("workstations" in e for e in errors)


def test_missing_column_detected(valid_data):
    valid_data["process_steps"] = valid_data["process_steps"].drop(columns=["is_va"])
    errors = validate_schema(valid_data)
    assert any("is_va" in e for e in errors)


def test_parse_dates_converts(valid_data):
    _parse_dates(valid_data)
    assert pd.api.types.is_datetime64_any_dtype(valid_data["production_orders"]["order_date"])


def test_load_sector_chimique():
    """Test de chargement réel du secteur chimique."""
    try:
        from modules.data_loader import load_sector
        data = load_sector("chimique")
        assert "workstations" in data
        assert len(data["workstations"]) > 0
        assert len(data["process_steps"]) > 0
    except FileNotFoundError:
        pytest.skip("Données chimique non trouvées (normal en CI sans données)")
