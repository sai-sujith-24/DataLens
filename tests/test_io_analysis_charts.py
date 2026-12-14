from io import BytesIO

import pandas as pd
import pytest

from datalens.analysis import (correlation_matrix, filter_frame, format_memory_usage,
                               format_number, frequency_table)
from datalens.charts import build_chart, recommended_charts
from datalens.io import read_dataset, to_csv_bytes, to_excel_bytes


def test_read_csv_and_reject_invalid_extension():
    frame = read_dataset(BytesIO(b"a,b\n1,2\n"), "rows.csv")
    assert frame.shape == (1, 2)
    with pytest.raises(ValueError, match="Unsupported"):
        read_dataset(BytesIO(b"data"), "data.json")


def test_exports_round_trip():
    frame = pd.DataFrame({"value": [1, 2], "name": ["A", "B"]})
    assert b"value,name" in to_csv_bytes(frame)
    excel = read_dataset(BytesIO(to_excel_bytes(frame)), "roundtrip.xlsx")
    pd.testing.assert_frame_equal(excel, frame)


def test_number_and_memory_formatting_avoid_exponents_and_zero_mb():
    assert format_number(50_000) == "50,000"
    assert format_number(1234.5) == "1,234.5"
    assert format_memory_usage(512) == "0.50 KB"
    assert format_memory_usage(1024 * 1024) == "1.00 MB"


def test_filter_frequency_and_correlation():
    frame = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6], "group": ["A", "A", "B"]})
    assert len(filter_frame(frame, "x", "greater than", 1)) == 2
    assert frequency_table(frame, "group").iloc[0]["Count"] == 2
    assert correlation_matrix(frame).loc["x", "y"] == pytest.approx(1.0)


def test_chart_factory_and_recommendations():
    frame = pd.DataFrame({"x": [1, 2, 3, 4], "y": [4, 2, 3, 1], "group": ["a", "a", "b", "b"]})
    assert "Scatter plot" in recommended_charts(frame)
    assert build_chart(frame, "Scatter plot", x="x", y="y").data
    assert build_chart(frame, "Correlation heatmap").data
    with pytest.raises(ValueError, match="numeric"):
        build_chart(frame, "Histogram", x="group")


def test_identifiers_are_ignored_by_automatic_chart_recommendations():
    frame = pd.DataFrame({"order_id": range(20), "transaction_key": [f"key-{i}" for i in range(20)]})
    assert recommended_charts(frame) == []

    frame["revenue"] = list(range(20))
    frame["region"] = ["North", "South"] * 10
    assert "Histogram" in recommended_charts(frame)
    assert "Bar chart" in recommended_charts(frame)


def test_excel_upload_and_duplicate_headers_are_supported():
    frame = pd.DataFrame({"amount": [2, 5], "segment": ["A", "B"]})
    loaded = read_dataset(BytesIO(to_excel_bytes(frame)), "sample.xlsx")
    pd.testing.assert_frame_equal(loaded, frame)

    duplicate_headers = read_dataset(BytesIO(b"name,name\nAda,Grace\n"), "headers.csv")
    assert duplicate_headers.columns[0] == "name"
    assert duplicate_headers.columns[1].startswith("name")
    assert duplicate_headers.columns.is_unique


def test_empty_csv_is_reported_clearly():
    with pytest.raises(ValueError, match="Could not read"):
        read_dataset(BytesIO(b""), "empty.csv")


def test_invalid_excel_upload_is_reported_clearly():
    with pytest.raises(ValueError, match="Could not read this file"):
        read_dataset(BytesIO(b"this is not an Excel workbook"), "broken.xlsx")


def test_histogram_can_group_by_category_and_pie_handles_categorical_missing():
    frame = pd.DataFrame({"segment": pd.Series(["A", "B", "A", "B"], dtype="category"),
                          "value": [1, 2, 3, 4]})
    histogram = build_chart(frame, "Histogram", x="segment", y="value")
    histogram_traces = [trace for trace in histogram.data if trace.type == "histogram"]
    assert {trace.name for trace in histogram_traces} == {"A", "B"}
    assert all(list(trace.x) in ([1, 3], [2, 4]) for trace in histogram_traces)
    pie_frame = pd.DataFrame({"segment": pd.Series(["A", None, "B", "A"], dtype="category")})
    pie = build_chart(pie_frame, "Pie chart", x="segment")
    assert "(missing)" in list(pie.data[0].labels)


def test_equals_filter_handles_boolean_datetime_and_category_values():
    frame = pd.DataFrame({
        "active": [True, False],
        "day": pd.to_datetime(["2025-01-01", "2025-01-02"]),
        "segment": pd.Series(["A", "B"], dtype="category"),
    })
    assert len(filter_frame(frame, "active", "equals", "True")) == 1
    assert len(filter_frame(frame, "day", "equals", "2025-01-02")) == 1
    assert len(filter_frame(frame, "segment", "equals", "B")) == 1
