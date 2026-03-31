"""
Configuration globale du simulateur Lean VSM.
Modifier ici les seuils et paramètres sans toucher au code métier.
"""

# ── Secteurs disponibles ────────────────────────────────────────────
SECTORS = {
    "chimique": {
        "label": "Industrie Chimique",
        "path": "data/chimique",
        "color": "#534AB7",
    },
    "fmcg": {
        "label": "FMCG / Grande Consommation",
        "path": "data/fmcg",
        "color": "#0F6E56",
    },
    "agroalimentaire": {
        "label": "Agroalimentaire",
        "path": "data/agroalimentaire",
        "color": "#993C1D",
    },
}

# ── Fichiers attendus par secteur ───────────────────────────────────
REQUIRED_FILES = [
    "workstations.csv",
    "production_orders.csv",
    "process_steps.csv",
    "quality_events.csv",
    "inventory_levels.csv",
    "timwood_observations.csv",
    "action_plan.csv",
]

# ── Seuils VSM ──────────────────────────────────────────────────────
VA_RATIO_BENCHMARK = 0.30        # 30% VA ratio = référence industrie
LEAD_TIME_WARNING_H = 72         # Alerte si lead time > 72h
OEE_WARNING = 0.65               # Alerte si OEE < 65%
OEE_WORLD_CLASS = 0.85           # OEE world class

# ── Scoring TIMWOOD ─────────────────────────────────────────────────
TIMWOOD_LABELS = {
    "T":  "Transport",
    "I":  "Inventory",
    "M":  "Motion",
    "W":  "Waiting",
    "O1": "Overproduction",
    "O2": "Over-processing",
    "D":  "Defects",
}

TIMWOOD_COLORS = {
    "T":  "#378ADD",
    "I":  "#EF9F27",
    "M":  "#7F77DD",
    "W":  "#D85A30",
    "O1": "#E24B4A",
    "O2": "#D4537E",
    "D":  "#1D9E75",
}

PRIORITY_THRESHOLDS = {
    "quick_win": 5.0,   # Score ≥ 5 → Quick Win
    "30j": 2.5,         # Score ≥ 2.5 → 30 jours
    # En dessous → 90 jours
}

# ── État cible — hypothèses de gains ───────────────────────────────
TARGET_WAIT_REDUCTION = 0.40     # Réduction attente visée : 40%
TARGET_TRANSPORT_REDUCTION = 0.30
TARGET_REWORK_REDUCTION = 0.50
TARGET_OEE_GAIN = 0.12           # +12 pts OEE sur goulet
TARGET_SETUP_REDUCTION = 0.25    # SMED : -25% setup

# ── UI Streamlit ────────────────────────────────────────────────────
APP_TITLE = "Lean VSM Simulator"
APP_ICON = "🏭"
APP_LAYOUT = "wide"
SIDEBAR_STATE = "expanded"

# ── Export PDF ──────────────────────────────────────────────────────
PDF_AUTHOR = "Lean VSM Simulator"
PDF_COMPANY = ""                 # À renseigner si besoin
PDF_OUTPUT_DIR = "reports"
