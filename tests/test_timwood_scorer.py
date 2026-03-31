"""Tests unitaires — timwood_scorer.py"""

import pytest
import pandas as pd
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.timwood_scorer import (
    compute_timwood_summary,
    get_top_actions,
    _score_to_horizon,
)


@pytest.fixture
def timwood_data():
    obs = pd.DataFrame({
        "obs_id": [f"OBS-{i:03d}" for i in range(10)],
        "workstation_id": ["WS-001"] * 5 + ["WS-002"] * 5,
        "order_id": ["ORD-001"] * 10,
        "obs_date": ["2023-01-10"] * 10,
        "waste_type": ["W", "W", "I", "D", "T", "O1", "O2", "M", "W", "I"],
        "waste_label": ["Waiting"]*2 + ["Inventory"] + ["Defects"] + ["Transport"]
                      + ["Overproduction"] + ["Over-processing"] + ["Motion"] + ["Waiting"] + ["Inventory"],
        "frequency_score": [5, 4, 3, 2, 1, 4, 3, 2, 5, 3],
        "impact_score":    [5, 4, 3, 3, 2, 4, 3, 2, 4, 3],
        "effort_score":    [1, 2, 3, 4, 5, 2, 3, 4, 1, 2],
        "priority_score":  [25.0, 8.0, 3.0, 1.5, 0.4, 8.0, 3.0, 1.0, 20.0, 4.5],
        "description":     [f"Obs {i}" for i in range(10)],
        "observer_role":   ["Lean_Coach"] * 10,
        "action_id":       [f"ACT-{i:03d}" for i in range(10)],
    })
    ws = pd.DataFrame({
        "workstation_id": ["WS-001", "WS-002"],
        "name": ["Poste_A", "Poste_B"],
    })
    return {"timwood_observations": obs, "workstations": ws}


def test_summary_has_all_waste_types(timwood_data):
    summary = compute_timwood_summary(timwood_data)
    present = set(summary["waste_type"].tolist())
    expected = {"W", "I", "D", "T", "O1", "O2", "M"}
    assert expected == present


def test_summary_sorted_by_priority(timwood_data):
    summary = compute_timwood_summary(timwood_data)
    scores = summary["priority_mean"].tolist()
    assert scores == sorted(scores, reverse=True)


def test_pct_sums_to_100(timwood_data):
    summary = compute_timwood_summary(timwood_data)
    assert abs(summary["pct_of_total"].sum() - 100.0) < 0.01


def test_top_actions_length(timwood_data):
    top = get_top_actions(timwood_data, n=3)
    assert len(top) == 3


def test_top_actions_sorted(timwood_data):
    top = get_top_actions(timwood_data, n=5)
    scores = top["priority_score"].tolist()
    assert scores == sorted(scores, reverse=True)


@pytest.mark.parametrize("score,expected", [
    (6.0, "quick_win"),
    (5.0, "quick_win"),
    (4.9, "30j"),
    (2.5, "30j"),
    (2.4, "90j"),
    (0.1, "90j"),
])
def test_score_to_horizon(score, expected):
    assert _score_to_horizon(score) == expected
