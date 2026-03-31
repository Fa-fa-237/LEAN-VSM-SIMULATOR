"""
Export PDF automatique du diagnostic Lean.
Génère un rapport complet avec KPIs, plan d'action et synthèse TIMWOOD.
"""

import os
import pandas as pd
from datetime import datetime
from config import PDF_AUTHOR, PDF_OUTPUT_DIR, TIMWOOD_LABELS, SECTORS

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    )
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def generate_report(data: dict, action_plan: pd.DataFrame, sector_key: str) -> str:
    """
    Génère le rapport PDF et retourne le chemin du fichier.
    """
    if not REPORTLAB_AVAILABLE:
        raise ImportError("reportlab non installé. Lancer : pip install reportlab")

    os.makedirs(PDF_OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(PDF_OUTPUT_DIR, f"diagnostic_lean_{sector_key}_{timestamp}.pdf")

    from modules.vsm_engine import compute_vsm_current_state, compute_vsm_kpis
    from modules.timwood_scorer import compute_timwood_summary

    kpis = compute_vsm_kpis(data)
    vsm = compute_vsm_current_state(data)
    timwood_summary = compute_timwood_summary(data)

    sector_label = SECTORS.get(sector_key, {}).get("label", sector_key)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title=f"Diagnostic Lean — {sector_label}",
        author=PDF_AUTHOR,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Styles personnalisés ─────────────────────────────────────────
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=20, spaceAfter=6,
        textColor=colors.HexColor("#26215C"),
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"],
        fontSize=14, spaceBefore=14, spaceAfter=6,
        textColor=colors.HexColor("#534AB7"),
    )
    body_style = styles["Normal"]
    caption_style = ParagraphStyle(
        "Caption", parent=styles["Normal"],
        fontSize=9, textColor=colors.grey,
    )

    # ── En-tête ──────────────────────────────────────────────────────
    story.append(Paragraph(f"Diagnostic Lean — {sector_label}", title_style))
    story.append(Paragraph(
        f"Rapport généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} · {PDF_AUTHOR}",
        caption_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#534AB7")))
    story.append(Spacer(1, 0.4*cm))

    # ── Section 1 : KPIs VSM ─────────────────────────────────────────
    story.append(Paragraph("1. KPIs VSM — État actuel", h2_style))

    kpi_data = [
        ["Indicateur", "Valeur", "Interprétation"],
        ["Lead time moyen", f"{kpis['lead_time_h']:.1f} h",
         "Durée totale ordre → livraison"],
        ["VA Ratio", f"{kpis['va_ratio_pct']:.1f} %",
         f"Benchmark industrie : {30:.0f}%"],
        ["OEE moyen", f"{kpis['oee_mean_pct']:.1f} %",
         f"World class : 85%"],
        ["Goulet principal", kpis["bottleneck_name"],
         "Poste contraignant le flux"],
        ["Actions Quick Win", str(kpis["quick_wins"]),
         "Actionnables immédiatement"],
    ]

    kpi_table = Table(kpi_data, colWidths=[5*cm, 3*cm, 9*cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#534AB7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.HexColor("#EEEDFE"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#AFA9EC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.4*cm))

    # ── Section 2 : TIMWOOD ──────────────────────────────────────────
    story.append(Paragraph("2. Analyse TIMWOOD — Gaspillages identifiés", h2_style))
    story.append(Paragraph(
        "Score de priorité = Fréquence (1–5) × Impact (1–5) / Effort (1–5). "
        "Score ≥ 5 = Quick Win.",
        body_style
    ))
    story.append(Spacer(1, 0.2*cm))

    tw_data = [["Type", "Label", "Score moy.", "Observations", "Horizon"]]
    for _, row in timwood_summary.iterrows():
        tw_data.append([
            row["waste_type"],
            row["waste_label"],
            f"{row['priority_mean']:.2f}",
            str(int(row["count"])),
            row["horizon"].replace("quick_win", "Quick Win"),
        ])

    tw_table = Table(tw_data, colWidths=[2*cm, 4.5*cm, 3*cm, 3*cm, 4.5*cm])
    tw_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F6E56")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.HexColor("#E1F5EE"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#5DCAA5")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tw_table)
    story.append(Spacer(1, 0.4*cm))

    # ── Section 3 : Top actions ──────────────────────────────────────
    story.append(Paragraph("3. Plan d'action — Top 10 priorités", h2_style))

    top10 = action_plan.head(10)
    act_data = [["Poste", "Gaspillage", "Score", "Gain (min)", "Gain (€)", "Horizon"]]
    for _, row in top10.iterrows():
        act_data.append([
            str(row.get("name", row.get("workstation_id", "—"))),
            TIMWOOD_LABELS.get(row["waste_type"], row["waste_type"]),
            f"{row['priority_score']:.2f}",
            f"{row['gain_time_min']:.1f}",
            f"{row['gain_cost_eur']:.0f}",
            row["horizon"].replace("quick_win", "Quick Win"),
        ])

    act_table = Table(act_data, colWidths=[4*cm, 3.5*cm, 2*cm, 2.5*cm, 2.5*cm, 2.5*cm])
    act_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#993C1D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.HexColor("#FAECE7"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#F0997B")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(act_table)
    story.append(Spacer(1, 0.6*cm))

    # ── Pied de page ─────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(Paragraph(
        "Rapport généré automatiquement par Lean VSM Simulator — open source · MIT License",
        caption_style
    ))

    doc.build(story)
    return output_path
