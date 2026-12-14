"""Reusable exploratory analysis helpers."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd


def format_number(value: object, decimals: int = 2) -> str:
    """Format a number for people: comma groups, no needless zeros or exponents."""
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return str(value)
    if not np.isfinite(number):
        return "—"
    if number == 0 or number.is_integer():
        return f"{number:,.0f}"
    return f"{number:,.{decimals}f}".rstrip("0").rstrip(".")


def format_memory_usage(byte_count: int | float) -> str:
    """Show small datasets in KB and larger ones in MB."""
    kb = float(byte_count) / 1024
    if kb < 1024:
        return f"{kb:,.2f} KB"
    return f"{kb / 1024:,.2f} MB"


def is_date_like_column(frame: pd.DataFrame, column: str) -> bool:
    """Recognize strongly date-like columns without treating plain years as dates."""
    if column not in frame.columns:
        return False
    values = frame[column]
    if pd.api.types.is_datetime64_any_dtype(values.dtype):
        return True
    if not (pd.api.types.is_object_dtype(values.dtype) or
            pd.api.types.is_string_dtype(values.dtype) or
            isinstance(values.dtype, pd.CategoricalDtype)):
        return False
    text = values.dropna().astype(str).str.strip()
    if text.empty:
        return False
    parsed = pd.to_datetime(text, errors="coerce", format="mixed")
    parse_ratio = float(parsed.notna().mean())
    explicit_date_ratio = float(text.str.contains(
        r"(?:\d{1,4}[-/]\d{1,2}[-/]\d{1,4}|\d{4}-\d{2})", regex=True
    ).mean())
    name = str(column).lower()
    date_name = any(token in name for token in ("date", "time", "timestamp", "datetime"))
    return parse_ratio >= 0.95 and (explicit_date_ratio >= 0.8 or date_name)


def is_identifier_column(frame: pd.DataFrame, column: str) -> bool:
    """Identify keys and near-unique labels that are poor automatic chart dimensions."""
    if column not in frame.columns:
        return False
    name = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(column)).lower()
    tokens = set(re.findall(r"[a-z0-9]+", name))
    if tokens.intersection({"id", "identifier", "index", "uuid", "guid", "serial", "key"}):
        return True
    if "number" in tokens and tokens.intersection({
        "account", "customer", "invoice", "order", "product", "sale", "serial", "tracking", "transaction", "user"
    }):
        return True
    values = frame[column].dropna()
    if len(values) < 10 or pd.api.types.is_numeric_dtype(values.dtype):
        return False
    return values.nunique(dropna=True) / len(values) >= 0.9


def descriptive_statistics(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or len(frame.columns) == 0:
        return pd.DataFrame()
    return frame.describe(include="all").transpose().reset_index(names="column")


def column_profile(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for column in frame.columns:
        values = frame[column]
        non_null = values.dropna()
        rows.append({
            "Column": str(column),
            "Data type": str(values.dtype),
            "Non-null": int(values.notna().sum()),
            "Missing": int(values.isna().sum()),
            "Unique": int(values.nunique(dropna=True)),
            "Example": str(non_null.iloc[0])[:80] if not non_null.empty else "—",
        })
    return pd.DataFrame(rows)


def correlation_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    numeric = frame.select_dtypes(include=["number"]).replace([float("inf"), float("-inf")], pd.NA)
    if numeric.shape[1] < 2:
        return pd.DataFrame()
    return numeric.corr(numeric_only=True)


def frequency_table(frame: pd.DataFrame, column: str, limit: int = 25) -> pd.DataFrame:
    if column not in frame.columns:
        raise ValueError("Choose a valid column.")
    counts = frame[column].value_counts(dropna=False).head(limit)
    return counts.rename_axis("Value").reset_index(name="Count")


def filter_frame(frame: pd.DataFrame, column: str, operator: str, value: object) -> pd.DataFrame:
    if column not in frame.columns:
        raise ValueError("Choose a valid column.")
    series = frame[column]
    if operator == "equals":
        # UI selectbox values are labels; compare their string forms for booleans,
        # timestamps, and categorical values as well as ordinary text.
        mask = series.astype("string").eq(str(value)).fillna(False)
    elif operator == "contains":
        mask = series.astype("string").str.contains(str(value), case=False, na=False)
    elif operator == "greater than":
        mask = pd.to_numeric(series, errors="coerce") > float(value)
    elif operator == "less than":
        mask = pd.to_numeric(series, errors="coerce") < float(value)
    elif operator == "is missing":
        mask = series.isna()
    elif operator == "is not missing":
        mask = series.notna()
    else:
        raise ValueError("Unsupported filter operator.")
    return frame.loc[mask].copy()
