"""Create a self-contained PDF summary with ReportLab and locally rendered charts."""
from __future__ import annotations

from html import escape
from io import BytesIO
from typing import Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .analysis import format_memory_usage, format_number, is_identifier_column
from .insights import generate_insights
from .quality import analyze_quality

INK = colors.HexColor("#172033")
PURPLE = colors.HexColor("#6558F5")
PALE = colors.HexColor("#F2F1FF")


def _text(value: object) -> str:
    return escape(str(value)).replace("\n", " ")


def _preferred_categorical_column(frame: pd.DataFrame) -> str | None:
    columns = [column for column in frame.select_dtypes(include=["object", "category", "bool", "string"]).columns
               if not is_identifier_column(frame, column)]
    if not columns:
        return None
    preferred = ("product", "region", "category", "segment", "department", "country")
    return sorted(columns, key=lambda column: (
        not any(token in str(column).lower() for token in preferred), columns.index(column)
    ))[0]


def _preferred_numeric_column(frame: pd.DataFrame) -> str | None:
    columns = [column for column in frame.select_dtypes(include=["number"]).columns
               if not is_identifier_column(frame, column)]
    return columns[0] if columns else None


def _key_findings_flowables(findings: list[Paragraph], heading: Paragraph) -> list[object]:
    """Keep the section heading attached to its first finding across page breaks."""
    if not findings:
        return [heading]
    return [KeepTogether([heading, findings[0]]), *findings[1:]]


def _chart_images(frame: pd.DataFrame) -> list[BytesIO]:
    images: list[BytesIO] = []
    numeric_column = _preferred_numeric_column(frame)
    if numeric_column:
        column = numeric_column
        values = pd.to_numeric(frame[column], errors="coerce").dropna()
        if len(values):
            fig, ax = plt.subplots(figsize=(7.6, 3.2))
            ax.hist(values, bins=min(18, max(6, int(len(values) ** .5))), color="#6558F5", edgecolor="white")
            ax.set_title(f"Distribution of {column}", loc="left", fontsize=12, weight="bold")
            ax.set_xlabel(column)
            ax.set_ylabel("Rows")
            ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: format_number(value, decimals=0)))
            ax.spines[["top", "right"]].set_visible(False)
            fig.tight_layout()
            buffer = BytesIO()
            fig.savefig(buffer, format="png", dpi=140, bbox_inches="tight")
            plt.close(fig)
            buffer.seek(0)
            images.append(buffer)
    column = _preferred_categorical_column(frame)
    if column:
        counts = frame[column].astype("string").fillna("(missing)").value_counts().head(8).sort_values()
        if len(counts):
            fig, ax = plt.subplots(figsize=(7.6, 3.2))
            counts.plot(kind="barh", ax=ax, color="#16A89A")
            ax.set_title(f"Most common values in {column}", loc="left", fontsize=12, weight="bold")
            ax.set_xlabel("Rows")
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: format_number(value, decimals=0)))
            ax.set_ylabel("")
            ax.spines[["top", "right", "left"]].set_visible(False)
            fig.tight_layout()
            buffer = BytesIO()
            fig.savefig(buffer, format="png", dpi=140, bbox_inches="tight")
            plt.close(fig)
            buffer.seek(0)
            images.append(buffer)
    return images


def build_pdf_report(frame: pd.DataFrame, dataset_name: str = "Uploaded dataset",
                     operations: Iterable[str] | None = None) -> bytes:
    """Return a downloadable PDF report generated entirely in memory."""
    if frame.shape[1] == 0:
        raise ValueError("A report requires at least one dataset column.")
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
                                 topMargin=17 * mm, bottomMargin=17 * mm, title=f"DataLens report — {dataset_name}",
                                 author="DataLens")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="DLTitle", parent=styles["Title"], textColor=INK, alignment=TA_LEFT,
                              fontName="Helvetica-Bold", fontSize=23, leading=27, spaceAfter=5))
    styles.add(ParagraphStyle(name="DLSub", parent=styles["Normal"], textColor=colors.HexColor("#65708A"),
                              fontSize=9.5, leading=14, spaceAfter=13))
    styles.add(ParagraphStyle(name="DLH2", parent=styles["Heading2"], textColor=INK, fontSize=13,
                              leading=17, spaceBefore=14, spaceAfter=7))
    styles.add(ParagraphStyle(name="DLBody", parent=styles["BodyText"], fontSize=9, leading=13, spaceAfter=5))
    styles.add(ParagraphStyle(name="DLSmall", parent=styles["BodyText"], fontSize=7.5, leading=10, textColor=colors.HexColor("#59647A")))
    story = [Paragraph("DataLens", styles["DLTitle"]),
             Paragraph("Intelligent Data Analysis Report · Descriptive analysis, quality checks and findings", styles["DLSub"]),
             Paragraph(_text(dataset_name), styles["Heading1"])]
    quality = analyze_quality(frame)
    overview = [
        ["Rows", f"{len(frame):,}", "Columns", f"{len(frame.columns):,}"],
        ["Quality score", f"{quality['score']}/100", "Duplicate rows", f"{quality['duplicate_rows']:,}"],
        ["Missing cells", f"{quality['missing_cells']:,}", "Memory", format_memory_usage(frame.memory_usage(deep=True).sum())],
    ]
    table = Table(overview, colWidths=[31 * mm, 45 * mm, 34 * mm, 45 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE), ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("BOX", (0, 0), (-1, -1), .5, colors.HexColor("#E2E3EF")),
    ]))
    story.extend([table, Paragraph("Data quality", styles["DLH2"]),
                  Paragraph(_text(quality["score_note"]), styles["DLSmall"]), Spacer(1, 5)])
    quality_rows = [["Check", "Result"]]
    quality_rows.extend([
        ["Missing values", f"{quality['missing_cells']:,}"],
        ["Duplicate rows", f"{quality['duplicate_rows']:,}"],
        ["Potential IQR outliers", f"{quality['outlier_cells']:,}"],
        ["Likely type inconsistencies", ", ".join(quality["inconsistent_columns"]) or "None detected"],
    ])
    qtable = Table(quality_rows, colWidths=[65 * mm, 90 * mm], repeatRows=1)
    qtable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F8FC")]),
        ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#E2E5EC")),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(qtable)
    story.append(Paragraph("Column profile", styles["DLH2"]))
    profile_rows = [["Column", "Type", "Missing", "Unique"]]
    for column in frame.columns[:30]:
        profile_rows.append([_text(column)[:34], _text(frame[column].dtype), f"{int(frame[column].isna().sum()):,}", f"{int(frame[column].nunique(dropna=True)):,}"])
    profile = Table(profile_rows, colWidths=[64 * mm, 40 * mm, 26 * mm, 25 * mm], repeatRows=1)
    profile.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F8FC")]),
        ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#E2E5EC")),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
    ]))
    story.append(profile)
    stats = frame.describe(include="all").transpose()
    stat_rows = [["Column", "Count", "Mean", "Std", "Min", "Median", "Max"]]
    for column in frame.select_dtypes(include=["number"]).columns[:12]:
        row = stats.loc[column]
        def fmt(key: str) -> str:
            try:
                return format_number(row[key]) if pd.notna(row[key]) else "—"
            except (TypeError, ValueError):
                return "—"
        stat_rows.append([_text(column)[:23], fmt("count"), fmt("mean"), fmt("std"), fmt("min"), fmt("50%"), fmt("max")])
    if len(stat_rows) > 1:
        story.extend([Paragraph("Numerical summary", styles["DLH2"]),
                      Table(stat_rows, colWidths=[41 * mm, 20 * mm, 22 * mm, 22 * mm, 19 * mm, 22 * mm, 19 * mm], repeatRows=1)])
        story[-1].setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), INK), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.3),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F8FC")]),
            ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#E2E5EC")),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
    findings = [Paragraph("• " + _text(insight.replace("**", "")), styles["DLBody"])
                for insight in generate_insights(frame)[:8]]
    heading = Paragraph("Key findings", styles["DLH2"])
    story.extend(_key_findings_flowables(findings, heading))
    operations = list(operations or [])
    story.append(Paragraph("Cleaning operations", styles["DLH2"]))
    if operations:
        for operation in operations:
            story.append(Paragraph("• " + _text(operation), styles["DLBody"]))
    else:
        story.append(Paragraph("No cleaning operations were recorded in this session.", styles["DLBody"]))
    charts = _chart_images(frame)
    if charts:
        story.append(Paragraph("Quick visual review", styles["DLH2"]))
        for chart in charts:
            story.append(KeepTogether([Image(chart, width=160 * mm, height=67 * mm), Spacer(1, 4)]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Interpretation note: automated checks are descriptive heuristics. Confirm domain rules, sampling, definitions, and context before acting on findings.", styles["DLSmall"]))
    document.build(story)
    return output.getvalue()
