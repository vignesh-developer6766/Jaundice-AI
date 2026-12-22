"""Server-side ReportLab PDF generator for non-diagnostic ILPD research reports (Module 8)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from typing import Any
import uuid
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.app.schemas.patient_schema import PatientInput

NAVY = colors.HexColor("#0F2942")
TEAL = colors.HexColor("#0F766E")
LIGHT_BG = colors.HexColor("#F3F6F9")
BORDER_SOFT = colors.HexColor("#D6E0EA")
WARN_BG = colors.HexColor("#FFFAEB")
WARN_BORDER = colors.HexColor("#F7D99C")

ILPD_SPEC_ROWS = [
    ("age", "Age", "years"),
    ("gender", "Gender", "category"),
    ("total_bilirubin", "Total Bilirubin (TB)", "mg/dL"),
    ("direct_bilirubin", "Direct Bilirubin (DB)", "mg/dL"),
    ("alkaline_phosphotase", "Alkaline Phosphatase (Alkphos)", "IU/L"),
    ("sgpt", "ALT / SGPT", "IU/L"),
    ("sgot", "AST / SGOT", "IU/L"),
    ("total_proteins", "Total Proteins (TP)", "g/dL"),
    ("albumin", "Albumin (ALB)", "g/dL"),
    ("ag_ratio", "Albumin/Globulin Ratio (A/G Ratio)", "ratio"),
]


def _render_shap_chart_png(contributions: list[dict[str, Any]]) -> io.BytesIO | None:
    """Render horizontal diverging SHAP contribution bar chart as in-memory PNG."""
    if not contributions:
        return None

    ordered = list(reversed(contributions[:10]))
    labels = [f"{item.get('feature', '?')} ({item.get('value', '—')})" for item in ordered]
    vals = [float(item.get("shap_value", 0.0)) for item in ordered]
    bar_colors = ["#B42318" if v >= 0 else "#0F766E" for v in vals]

    fig, ax = plt.subplots(figsize=(6.4, 3.1))
    ax.barh(labels, vals, color=bar_colors, height=0.62)
    ax.axvline(0.0, color="#64748B", linewidth=1.0)
    ax.set_xlabel("SHAP Contribution (Selector-1 Probability Shift)", fontsize=8.5)
    ax.set_title("Local ExactExplainer Feature Attribution", fontsize=9.5, color="#0F2942", fontweight="bold")
    ax.tick_params(axis="both", labelsize=8)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def build_research_pdf_report(
    *,
    patient: PatientInput,
    predicted_class: int,
    class_label: str,
    class_1_probability: float,
    experimental_risk_band: str,
    model_key: str,
    model_version: str,
    disclaimer: str,
    shap_contributions: list[dict[str, Any]] | None = None,
    eye_analysis_summary: str | None = None,
    patient_code: str | None = None,
    notes: str | None = None,
    assessed_at_iso: str | None = None,
) -> tuple[str, bytes]:
    """Build a valid multi-section non-diagnostic PDF research assessment report."""
    report_uuid = str(uuid.uuid4())
    timestamp_str = assessed_at_iso or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="Jaundice AI — Experimental Research Assessment Report",
        author="Jaundice AI Platform",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "JaundiceTitle",
        parent=styles["Heading1"],
        fontSize=15,
        leading=19,
        textColor=NAVY,
        spaceAfter=4,
    )
    h2_style = ParagraphStyle(
        "JaundiceH2",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=TEAL,
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "JaundiceBody",
        parent=styles["BodyText"],
        fontSize=9.2,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
    )
    warn_style = ParagraphStyle(
        "JaundiceWarn",
        parent=body_style,
        fontSize=8.8,
        leading=12.5,
        textColor=colors.HexColor("#7A4B00"),
    )

    story: list[Any] = []

    # 1. Header — No fake hospital logos or physician signatures
    story.append(Paragraph("Jaundice AI — Experimental Research Assessment Report", title_style))
    meta_text = (
        f"<b>Report ID:</b> {escape(report_uuid)} &nbsp;|&nbsp; "
        f"<b>Generated:</b> {escape(timestamp_str)}<br/>"
        f"<b>Model Pipeline:</b> {escape(model_key)} (Version {escape(model_version)})"
    )
    if patient_code:
        meta_text += f" &nbsp;|&nbsp; <b>Coded Reference:</b> {escape(patient_code)}"
    story.append(Paragraph(meta_text, body_style))
    story.append(Spacer(1, 8))

    # 2. Mandatory Prominent Disclaimer Box
    disc_table = Table(
        [[Paragraph(f"<b>AI-Generated Research Output Only:</b> {escape(disclaimer)}", warn_style)]],
        colWidths=[7.2 * inch],
    )
    disc_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                ("BOX", (0, 0), (-1, -1), 0.8, WARN_BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(disc_table)

    # 3. Experimental ILPD Classification Result
    story.append(Paragraph("1. Experimental ILPD Classification Summary", h2_style))
    summary_rows = [
        ["Predicted ILPD Class", f"Selector {predicted_class} — {class_label}"],
        [
            "Model-Estimated Selector-1 Probability",
            f"{class_1_probability * 100:.2f}% ({class_1_probability:.4f}) — model probability only, not medical certainty",
        ],
        [
            "Experimental Probability Partition",
            f"{experimental_risk_band} (research partition only; NOT clinical jaundice severity)",
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[2.3 * inch, 4.9 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_SOFT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.8),
                ("TEXTCOLOR", (0, 0), (-1, -1), NAVY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)

    # 4. Entered 10 ILPD LFT Values
    story.append(Paragraph("2. Entered Laboratory Function Parameters (10 ILPD Inputs)", h2_style))
    lft_rows = [["Parameter", "Entered Value", "Unit"]]
    for attr, label, unit in ILPD_SPEC_ROWS:
        val = getattr(patient, attr)
        lft_rows.append([label, str(val), unit])

    lft_table = Table(lft_rows, colWidths=[3.5 * inch, 2.0 * inch, 1.7 * inch])
    lft_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_SOFT),
                ("FONTSIZE", (0, 0), (-1, -1), 8.7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(lft_table)

    # 5. SHAP Explanation (Table + Embedded Chart if provided)
    story.append(Paragraph("3. Explainable AI — SHAP Attribution Summary", h2_style))
    if shap_contributions:
        chart_buf = _render_shap_chart_png(shap_contributions)
        if chart_buf is not None:
            story.append(RLImage(chart_buf, width=6.2 * inch, height=3.0 * inch))
            story.append(Spacer(1, 6))

        shap_rows = [["Rank", "Feature", "Input Value", "SHAP Shift", "Direction"]]
        for item in shap_contributions[:10]:
            shap_val = float(item.get("shap_value", 0.0))
            shap_rows.append(
                [
                    f"#{item.get('rank', '-')}",
                    str(item.get("feature", "")),
                    str(item.get("value", "—")),
                    f"{shap_val:+.4f}",
                    str(item.get("direction", "")),
                ]
            )
        shap_table = Table(
            shap_rows,
            colWidths=[0.65 * inch, 1.75 * inch, 1.45 * inch, 1.45 * inch, 1.9 * inch],
        )
        shap_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER_SOFT),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(shap_table)
    else:
        story.append(
            Paragraph(
                "SHAP feature attributions were not included or unavailable for this report.",
                body_style,
            )
        )

    # 6. Optional Experimental Eye-Image Summary
    story.append(Paragraph("4. Optional Experimental Eye-Image (Sclera) Result", h2_style))
    eye_text = (
        escape(eye_analysis_summary.strip())
        if eye_analysis_summary and eye_analysis_summary.strip()
        else "Not included in this assessment (experimental sclera computer vision module)."
    )
    story.append(Paragraph(eye_text, body_style))

    # 7. Optional Study Notes (escaped & wrapping safely)
    if notes and notes.strip():
        story.append(Paragraph("5. Research Notes", h2_style))
        story.append(Paragraph(escape(notes.strip()).replace("\n", "<br/>"), body_style))

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "<i>Notice: Generated automatically by Jaundice AI Research Platform. "
            "No hospital endorsement, clinical validation, or physician signature is implied.</i>",
            body_style,
        )
    )

    doc.build(story)
    return report_uuid, buf.getvalue()
