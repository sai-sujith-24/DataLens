"""Small, copy-on-write dataset cleaning operations."""
from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd


def remove_duplicates(frame: pd.DataFrame, keep: str = "first") -> tuple[pd.DataFrame, int]:
    if keep not in {"first", "last"}:
        raise ValueError("keep must be 'first' or 'last'.")
    cleaned = frame.drop_duplicates(keep=keep).reset_index(drop=True)
    return cleaned, len(frame) - len(cleaned)


def fill_missing(frame: pd.DataFrame, columns: Iterable[str], method: str, custom_value: Any = None) -> tuple[pd.DataFrame, int]:
    selected = list(columns)
    if not selected or any(column not in frame.columns for column in selected):
        raise ValueError("Choose one or more valid columns.")
    if method not in {"mean", "median", "mode", "custom"}:
        raise ValueError("Choose mean, median, mode, or custom.")
    cleaned = frame.copy()
    changed = 0
    for column in selected:
        nulls = int(cleaned[column].isna().sum())
        if nulls == 0:
            continue
        summary_values = cleaned[column]
        if pd.api.types.is_numeric_dtype(cleaned[column]):
            summary_values = cleaned[column].replace([np.inf, -np.inf], np.nan)
        if method in {"mean", "median", "mode"} and summary_values.notna().sum() == 0:
            raise ValueError(f"Cannot use {method} for '{column}' because it has no finite, non-missing values. Use a custom value.")
        if method == "mean":
            if not pd.api.types.is_numeric_dtype(cleaned[column]):
                raise ValueError(f"Mean can only be used for numeric column '{column}'.")
            value = summary_values.mean()
        elif method == "median":
            if not pd.api.types.is_numeric_dtype(cleaned[column]):
                raise ValueError(f"Median can only be used for numeric column '{column}'.")
            value = summary_values.median()
        elif method == "mode":
            modes = summary_values.mode(dropna=True)
            if modes.empty:
                continue
            value = modes.iloc[0]
        else:
            value = custom_value
            if value is None or pd.isna(value):
                raise ValueError("Enter a non-missing custom fill value.")
            if isinstance(cleaned[column].dtype, pd.CategoricalDtype) and value not in cleaned[column].cat.categories:
                cleaned[column] = cleaned[column].cat.add_categories([value])
        cleaned[column] = cleaned[column].fillna(value)
        changed += nulls
    return cleaned, changed


def remove_missing_rows(frame: pd.DataFrame, columns: Iterable[str] | None = None) -> tuple[pd.DataFrame, int]:
    subset = list(columns) if columns else None
    if subset and any(column not in frame.columns for column in subset):
        raise ValueError("Choose valid columns.")
    cleaned = frame.dropna(subset=subset).reset_index(drop=True)
    return cleaned, len(frame) - len(cleaned)


def rename_column(frame: pd.DataFrame, old_name: str, new_name: str) -> pd.DataFrame:
    name = str(new_name).strip()
    if old_name not in frame.columns:
        raise ValueError("The selected column no longer exists.")
    if not name:
        raise ValueError("A new column name is required.")
    if name != old_name and name in frame.columns:
        raise ValueError(f"A column named '{name}' already exists.")
    return frame.rename(columns={old_name: name})


def drop_columns(frame: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    selected = list(columns)
    if not selected or any(column not in frame.columns for column in selected):
        raise ValueError("Choose one or more valid columns.")
    if len(selected) >= len(frame.columns):
        raise ValueError("At least one column must remain.")
    return frame.drop(columns=selected)


def convert_column(frame: pd.DataFrame, column: str, target_type: str) -> pd.DataFrame:
    if column not in frame.columns:
        raise ValueError("The selected column no longer exists.")
    cleaned = frame.copy()
    try:
        if target_type == "numeric":
            cleaned[column] = pd.to_numeric(cleaned[column], errors="raise")
        elif target_type == "datetime":
            cleaned[column] = pd.to_datetime(cleaned[column], errors="raise", format="mixed")
        elif target_type == "text":
            cleaned[column] = cleaned[column].astype("string")
        elif target_type == "category":
            cleaned[column] = cleaned[column].astype("category")
        else:
            raise ValueError("Choose numeric, datetime, text, or category.")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Could not convert '{column}' to {target_type}: {exc}") from exc
    return cleaned


def handle_outliers(frame: pd.DataFrame, columns: Iterable[str], method: str) -> tuple[pd.DataFrame, int]:
    selected = list(columns)
    if not selected or any(column not in frame.columns for column in selected):
        raise ValueError("Choose one or more valid columns.")
    if method not in {"clip", "remove"}:
        raise ValueError("Choose clip or remove.")
    cleaned = frame.copy()
    row_mask = pd.Series(False, index=cleaned.index)
    changed = 0
    for column in selected:
        if not pd.api.types.is_numeric_dtype(cleaned[column]):
            raise ValueError(f"Outlier handling requires numeric column '{column}'.")
        values = pd.to_numeric(cleaned[column], errors="coerce")
        infinite = (values.eq(np.inf) | values.eq(-np.inf)).fillna(False).astype(bool)
        finite_values = values.mask(infinite).dropna()
        if len(finite_values) < 4:
            if method == "remove" and infinite.any():
                changed += int(infinite.sum())
                row_mask |= infinite
            elif method == "clip" and infinite.any():
                raise ValueError(f"Cannot estimate IQR bounds for '{column}' with fewer than four finite values. Choose row removal or review the values manually.")
            continue
        q1, q3 = finite_values.quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        is_outlier = (infinite | ((values < low) | (values > high)).fillna(False)).astype(bool)
        changed += int(is_outlier.sum())
        if method == "clip":
            cleaned[column] = values.clip(lower=low, upper=high)
        else:
            row_mask |= is_outlier
    if method == "remove":
        cleaned = cleaned.loc[~row_mask].reset_index(drop=True)
    return cleaned, changed
