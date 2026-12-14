"""Transparent data-quality checks. The score is a heuristic, not a certification."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import is_date_like_column


def outlier_counts(frame: pd.DataFrame) -> dict[str, int]:
    """Count Tukey 1.5-IQR outliers per numeric column, ignoring non-finite values."""
    counts: dict[str, int] = {}
    for column in frame.select_dtypes(include=["number"]).columns:
        values = pd.to_numeric(frame[column], errors="coerce")
        infinite = (values.eq(np.inf) | values.eq(-np.inf)).fillna(False).astype(bool)
        finite_values = values.mask(infinite).dropna()
        if len(finite_values) < 4:
            if infinite.any():
                counts[column] = int(infinite.sum())
            continue
        q1, q3 = finite_values.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        is_outlier = infinite | ((values < low) | (values > high)).fillna(False)
        counts[column] = int(is_outlier.sum())
    return counts


def inconsistent_columns(frame: pd.DataFrame) -> list[str]:
    """Flag object columns that appear mostly numeric or date-like."""
    flagged: list[str] = []
    for column in frame.select_dtypes(include=["object", "string"]).columns:
        if is_date_like_column(frame, column):
            continue
        values = frame[column].dropna().astype(str).str.strip()
        if values.empty:
            continue
        numeric_ratio = pd.to_numeric(values, errors="coerce").notna().mean()
        date_ratio = pd.to_datetime(values, errors="coerce", format="mixed").notna().mean()
        if max(numeric_ratio, date_ratio) >= 0.8:
            flagged.append(str(column))
    return flagged


def analyze_quality(frame: pd.DataFrame) -> dict:
    rows, columns = frame.shape
    total_cells = max(rows * columns, 1)
    missing_cells = int(frame.isna().sum().sum())
    duplicate_rows = int(frame.duplicated().sum()) if rows else 0
    outliers = outlier_counts(frame)
    outlier_cells = sum(outliers.values())
    inconsistent = inconsistent_columns(frame)
    missing_ratio = missing_cells / total_cells
    duplicate_ratio = duplicate_rows / max(rows, 1)
    numeric_column_count = max(len(frame.select_dtypes(include=["number"]).columns), 1)
    outlier_ratio = outlier_cells / max(rows * numeric_column_count, 1)
    inconsistent_ratio = len(inconsistent) / max(columns, 1)
    # Weights: missingness 40%, duplicate rows 30%, outlier cells 20%, type flags 10%.
    score = 0 if rows == 0 or columns == 0 else round(100 * (1 - (0.40 * missing_ratio + 0.30 * duplicate_ratio + 0.20 * outlier_ratio + 0.10 * inconsistent_ratio)))
    score = int(min(100, max(0, score)))
    suggestions: list[str] = []
    if rows == 0:
        suggestions.append("The dataset has no data rows, so quality cannot be assessed. Add observations before interpreting the score.")
    missing_by_column = frame.isna().sum()
    for column, count in missing_by_column[missing_by_column > 0].sort_values(ascending=False).items():
        suggestions.append(f"Handle {int(count):,} missing value(s) in **{column}** using a suitable fill or row removal.")
    if duplicate_rows:
        suggestions.append(f"Review and remove {duplicate_rows:,} duplicate row(s) if they are accidental.")
    for column, count in outliers.items():
        if count:
            suggestions.append(f"Inspect {count:,} potential IQR outlier(s) in **{column}** before clipping or removing them.")
    for column in inconsistent:
        suggestions.append(f"Check **{column}**: many values look numeric or date-like but the stored type is text.")
    if not suggestions:
        suggestions.append("No common issues were detected by these checks. Validate business rules and source definitions separately.")
    return {
        "score": score,
        "rows": rows,
        "columns": columns,
        "missing_cells": missing_cells,
        "missing_by_column": missing_by_column,
        "duplicate_rows": duplicate_rows,
        "outlier_counts": outliers,
        "outlier_cells": outlier_cells,
        "inconsistent_columns": inconsistent,
        "suggestions": suggestions,
        "score_note": "Heuristic: 100 minus weighted missing-cell, duplicate-row, IQR-outlier-cell, and likely-type-inconsistency rates (40/30/20/10). Empty datasets score 0 because there are no observations to assess. This is a triage signal, not a universal quality standard.",
    }
