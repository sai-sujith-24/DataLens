import pandas as pd

from datalens.quality import analyze_quality, inconsistent_columns, outlier_counts


def test_quality_flags_missing_duplicates_outliers_and_types():
    frame = pd.DataFrame({"n": [1, 2, 3, 4, 100, None, 1], "text_num": ["1", "2", "3", "4", "5", "6", "1"]})
    result = analyze_quality(frame)
    assert result["missing_cells"] == 1
    assert result["duplicate_rows"] == 1
    assert result["outlier_counts"]["n"] == 1
    assert "text_num" in result["inconsistent_columns"]
    assert 0 <= result["score"] <= 100
    assert "40/30/20/10" in result["score_note"]


def test_empty_dataset_quality_is_safe():
    result = analyze_quality(pd.DataFrame(columns=["a", "b"]))
    assert result["score"] == 0
    assert any("no data rows" in suggestion for suggestion in result["suggestions"])
    assert result["missing_cells"] == 0
    assert result["suggestions"]


def test_iqr_count_ignores_small_columns():
    assert outlier_counts(pd.DataFrame({"x": [1, 100, 3]})) == {}


def test_quality_counts_infinite_numeric_values_as_outliers():
    import numpy as np

    report = analyze_quality(pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0, np.inf]}))
    assert report["outlier_counts"]["value"] == 1


def test_valid_date_strings_are_not_flagged_as_type_inconsistencies():
    frame = pd.DataFrame({
        "order_date": pd.date_range("2025-01-01", periods=12).strftime("%Y-%m-%d"),
        "quantity_text": [str(value) for value in range(12)],
    })
    assert "order_date" not in inconsistent_columns(frame)
    assert "quantity_text" in inconsistent_columns(frame)
