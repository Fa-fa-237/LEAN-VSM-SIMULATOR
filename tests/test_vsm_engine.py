"""Tests unitaires — vsm_engine.py"""

import pytest
import pandas as pd
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.vsm_engine import compute_vsm_kpis, compute_vsm_current_state, _va_ratio


@pytest.fixture
def sample_data():
    ws = pd.DataFrame({
        "workstation_id": ["WS-001", "WS-002"],
        "name": ["Poste_A", "Poste_B"],
        "oee_rate": [0.75, 0.65],
        "bottleneck_flag": [False, True],
        "available_time_min": [840.0, 840.0],
        "nb_operators": [3, 4],
        "takt_time_target_min": [15.0, 12.0],
    })
    steps = pd.DataFrame({
        "step_id": [f"S{i}" for i in range(6)],
        "order_id": ["ORD-001"] * 3 + ["ORD-002"] * 3,
        "workstation_id": ["WS-001", "WS-002", "WS-001", "WS-002", "WS-001", "WS-002"],
        "step_sequence": [1, 2, 1, 2, 1, 2],
        "cycle_time_min": [10.0, 12.0, 11.0, 13.0, 9.0, 14.0],
        "setup_time_min": [5.0, 6.0, 5.0, 6.0, 5.0, 6.0],
        "wait_time_min": [30.0, 45.0, 28.0, 50.0, 32.0, 42.0],
        "transport_time_min": [5.0, 3.0, 4.0, 3.0, 5.0, 4.0],
        "rework_time_min": [0.0, 2.0, 0.0, 0.0, 1.0, 0.0],
        "is_va": [True, True, True, True, True, True],
        "planned_start": ["2023-01-01 08:00:00"] * 6,
        "actual_start": ["2023-01-01 08:30:00"] * 6,
    })
    orders = pd.DataFrame({
        "order_id": ["ORD-001", "ORD-002"],
        "order_date": ["2023-01-01", "2023-01-02"],
        "due_date": ["2023-01-05", "2023-01-06"],
        "qty_ordered": [100, 200],
        "qty_produced": [98, 195],
    })
    actions = pd.DataFrame({
        "action_id": ["ACT-001", "ACT-002", "ACT-003"],
        "waste_type": ["W", "I", "D"],
        "priority_score": [6.0, 4.0, 2.0],
        "horizon": ["quick_win", "30j", "90j"],
        "status": ["open", "open", "open"],
    })
    quality = pd.DataFrame({
        "event_id": ["QEV-001"],
        "step_id": ["S1"],
        "order_id": ["ORD-001"],
        "event_type": ["defect"],
        "cost_impact_eur": [150.0],
    })
    inventory = pd.DataFrame({
        "inventory_id": ["INV-001"],
        "workstation_id": ["WS-001"],
        "storage_cost_eur": [200.0],
    })
    timwood = pd.DataFrame({
        "obs_id": ["OBS-001"],
        "workstation_id": ["WS-002"],
        "waste_type": ["W"],
        "frequency_score": [4],
        "impact_score": [5],
        "effort_score": [2],
        "priority_score": [10.0],
        "obs_date": ["2023-01-10"],
    })
    return {
        "workstations": ws,
        "process_steps": steps,
        "production_orders": orders,
        "action_plan": actions,
        "quality_events": quality,
        "inventory_levels": inventory,
        "timwood_observations": timwood,
    }


def test_va_ratio_range(sample_data):
    steps = sample_data["process_steps"]
    ratio = _va_ratio(steps)
    assert 0.0 <= ratio <= 1.0, f"VA ratio hors range : {ratio}"


def test_va_ratio_correct(sample_data):
    steps = sample_data["process_steps"]
    ratio = _va_ratio(steps)
    va = steps[steps["is_va"]]["cycle_time_min"].sum()
    nva = steps["wait_time_min"].sum() + steps["transport_time_min"].sum() + steps["rework_time_min"].sum()
    expected = va / (va + nva)
    assert abs(ratio - expected) < 1e-9


def test_compute_vsm_kpis_returns_keys(sample_data):
    kpis = compute_vsm_kpis(sample_data)
    for key in ["lead_time_h", "va_ratio_pct", "oee_mean_pct", "bottleneck_name", "quick_wins"]:
        assert key in kpis, f"Clé manquante : {key}"


def test_lead_time_positive(sample_data):
    kpis = compute_vsm_kpis(sample_data)
    assert kpis["lead_time_h"] > 0


def test_bottleneck_detected(sample_data):
    kpis = compute_vsm_kpis(sample_data)
    assert kpis["bottleneck_name"] == "Poste_B"


def test_quick_wins_count(sample_data):
    kpis = compute_vsm_kpis(sample_data)
    assert kpis["quick_wins"] == 1


def test_current_state_structure(sample_data):
    result = compute_vsm_current_state(sample_data)
    assert "by_workstation" in result
    assert "lead_time_mean_h" in result
    assert "va_ratio_pct" in result
    assert not result["by_workstation"].empty


def test_current_state_va_ratio_pct(sample_data):
    result = compute_vsm_current_state(sample_data)
    assert 0 < result["va_ratio_pct"] < 100
