"""Conservative, rule-based insights grounded in descriptive statistics."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .analysis import format_number, is_identifier_column
from .quality import analyze_quality


def generate_insights(frame: pd.DataFrame) -> list[str]:
    if frame.empty:
        return ["This dataset has no rows yet, so statistical insights cannot be calculated."]
    findings: list[str] = []
    quality = analyze_quality(frame)
    if quality["missing_cells"]:
        pct = quality["missing_cells"] / max(frame.size, 1) * 100
        findings.append(f"{quality['missing_cells']:,} cells ({pct:.1f}% of all cells) are missing. Check whether missingness is concentrated in particular columns or records before filling values.")
    if quality["duplicate_rows"]:
        findings.append(f"{quality['duplicate_rows']:,} fully duplicate row(s) were found. Confirm whether these represent repeated events or accidental duplicates before removing them.")
    for column, count in quality["outlier_counts"].items():
        if count:
            findings.append(f"{count:,} value(s) in **{column}** fall outside the 1.5×IQR range. These are candidates for review, not automatically errors.")
    numeric = frame.select_dtypes(include=["number"])
    if numeric.shape[1] >= 2:
        corr = numeric.corr(numeric_only=True)
        pairs = []
        for i, left in enumerate(corr.columns):
            for right in corr.columns[i + 1:]:
                value = corr.loc[left, right]
                if pd.notna(value) and abs(value) >= 0.7:
                    pairs.append((abs(float(value)), float(value), str(left), str(right)))
        for _, value, left, right in sorted(pairs, reverse=True)[:3]:
            strength = "strong positive" if value > 0 else "strong negative"
            findings.append(f"**{left}** and **{right}** have a {strength} linear correlation (r = {value:.2f}). Correlation alone does not show that one variable causes the other.")
    # Medians limit the effect of isolated extreme values; this is descriptive, not a forecast.
    date_candidates = list(frame.select_dtypes(include=["datetime", "datetimetz"]).columns)
    for column in frame.select_dtypes(include=["object", "string"]).columns:
        values = frame[column].dropna().astype(str).str.strip()
        parsed = pd.to_datetime(values, errors="coerce", format="mixed")
        name = str(column).lower()
        name_suggests_date = any(token in name for token in ("date", "time", "timestamp", "datetime", "year", "month"))
        explicit_date_pattern = values.str.contains(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", regex=True).mean() >= 0.8 if len(values) else False
        if parsed.notna().mean() >= 0.8 and parsed.nunique(dropna=True) >= 8 and (name_suggests_date or explicit_date_pattern):
            date_candidates.append(column)
    trend_added = False
    for date_column in dict.fromkeys(date_candidates):
        dates = pd.to_datetime(frame[date_column], errors="coerce", format="mixed")
        for value_column in numeric.columns:
            observations = pd.DataFrame({"date": dates, "value": pd.to_numeric(frame[value_column], errors="coerce")}).dropna()
            daily = observations.groupby("date")["value"].median().sort_index()
            if len(daily) < 8:
                continue
            midpoint = len(daily) // 2
            first_median = float(daily.iloc[:midpoint].median())
            second_median = float(daily.iloc[midpoint:].median())
            if first_median == 0 or not np.isfinite(first_median) or not np.isfinite(second_median):
                continue
            change_pct = (second_median - first_median) / abs(first_median) * 100
            if abs(change_pct) >= 10:
                direction = "higher" if change_pct > 0 else "lower"
                findings.append(f"Across **{date_column}**, the median daily **{value_column}** in the second half is {abs(change_pct):.1f}% {direction} than in the first half ({format_number(first_median)} vs {format_number(second_median)}). Medians reduce the influence of isolated extreme values. This is a descriptive comparison, not a forecast.")
                trend_added = True
                break
        if trend_added:
            break
    for column in frame.select_dtypes(include=["object", "category", "string"]).columns[:8]:
        counts = frame[column].dropna().astype(str).value_counts()
        if len(counts) >= 2 and counts.iloc[0] / max(counts.sum(), 1) >= 0.5:
            findings.append(f"**{counts.index[0]}** is the most common value in **{column}** ({counts.iloc[0]:,} of {counts.sum():,} non-missing entries, {counts.iloc[0] / counts.sum() * 100:.1f}%).")
    for column in numeric.columns[:8]:
        values = pd.to_numeric(numeric[column], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if len(values) >= 4 and values.nunique() > 1:
            findings.append(f"**{column}** ranges from {format_number(values.min())} to {format_number(values.max())}, with a median of {format_number(values.median())} across {len(values):,} valid values.")
    if not findings:
        findings.append("No strong patterns passed the dashboard's conservative checks. Try grouping or filtering the data to investigate a focused question.")
    return findings[:12]
