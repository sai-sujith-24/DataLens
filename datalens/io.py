"""Safe in-memory dataset loading and export helpers."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xlsm", ".xls"}


def read_dataset(source: str | Path | BinaryIO, filename: str | None = None) -> pd.DataFrame:
    """Read a CSV or Excel workbook without writing the upload to disk."""
    name = filename or getattr(source, "name", str(source))
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file format. Upload a CSV or Excel workbook.")
    try:
        if suffix == ".csv":
            frame = pd.read_csv(source)
        else:
            frame = pd.read_excel(source)
    except Exception as exc:
        # Excel engines can raise zipfile/openpyxl exceptions that vary by
        # library version; convert malformed uploads into one user-facing error.
        raise ValueError(f"Could not read this file: {exc}") from exc
    if frame.empty and len(frame.columns) == 0:
        raise ValueError("The file is empty or does not contain a header row.")
    if len(frame.columns) == 0:
        raise ValueError("The dataset must contain at least one column.")
    frame.columns = [str(column).strip() or f"column_{i + 1}" for i, column in enumerate(frame.columns)]
    # Avoid ambiguous duplicate labels, which make later column operations unsafe.
    if frame.columns.duplicated().any():
        counts: dict[str, int] = {}
        names = []
        for column in frame.columns:
            counts[column] = counts.get(column, 0) + 1
            names.append(column if counts[column] == 1 else f"{column}_{counts[column]}")
        frame.columns = names
    return frame


def to_csv_bytes(frame: pd.DataFrame) -> bytes:
    return frame.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(frame: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Data")
    return buffer.getvalue()
