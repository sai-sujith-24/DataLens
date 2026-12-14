import pandas as pd
import pytest

from datalens.cleaning import (convert_column, drop_columns, fill_missing, handle_outliers,
                               remove_duplicates, remove_missing_rows, rename_column)


def test_fill_missing_mean_and_custom(sample_frame):
    filled, count = fill_missing(sample_frame, ["value"], "mean")
    assert count == 1
    assert filled["value"].isna().sum() == 0
    assert sample_frame["value"].isna().sum() == 1
    custom, custom_count = fill_missing(sample_frame, ["group"], "custom", "Unknown")
    assert custom_count == 1
    assert custom.loc[5, "group"] == "Unknown"


def test_fill_numeric_method_rejects_text(sample_frame):
    with pytest.raises(ValueError, match="numeric"):
        fill_missing(sample_frame, ["group"], "median")


def test_duplicate_and_missing_removal(sample_frame):
    duplicated = pd.concat([sample_frame, sample_frame.iloc[[0]]], ignore_index=True)
    deduped, count = remove_duplicates(duplicated)
    assert count == 1
    assert len(deduped) == len(sample_frame)
    complete, removed = remove_missing_rows(sample_frame, ["group"])
    assert removed == 1
    assert complete["group"].notna().all()


def test_remove_missing_rows_all_columns_and_selected_column_scope():
    frame = pd.DataFrame({"a": [1, None, 3], "b": ["x", "y", None]})
    complete, removed = remove_missing_rows(frame)
    assert removed == 2
    assert complete.isna().sum().sum() == 0

    scoped, scoped_removed = remove_missing_rows(frame, ["a"])
    assert scoped_removed == 1
    assert scoped["a"].isna().sum() == 0
    assert scoped["b"].isna().sum() == 1


def test_rename_drop_and_preserve_one_column(sample_frame):
    renamed = rename_column(sample_frame, "group", "segment")
    assert "segment" in renamed
    with pytest.raises(ValueError, match="already exists"):
        rename_column(sample_frame, "group", "value")
    with pytest.raises(ValueError, match="At least one"):
        drop_columns(sample_frame, sample_frame.columns)
    assert list(drop_columns(sample_frame, ["maybe_number"]).columns) == ["value", "group"]


def test_convert_column_numeric_and_datetime():
    frame = pd.DataFrame({"n": ["1", "2.5"], "day": ["2025-01-01", "2025-01-02"]})
    assert str(convert_column(frame, "n", "numeric")["n"].dtype).startswith("float")
    assert pd.api.types.is_datetime64_any_dtype(convert_column(frame, "day", "datetime")["day"])
    with pytest.raises(ValueError, match="Could not convert"):
        convert_column(pd.DataFrame({"n": ["x"]}), "n", "numeric")


def test_outlier_clip_and_remove(sample_frame):
    clipped, count = handle_outliers(sample_frame, ["value"], "clip")
    assert count == 1
    assert clipped["value"].max() < 100
    removed, count = handle_outliers(sample_frame, ["value"], "remove")
    assert count == 1
    assert len(removed) == len(sample_frame) - 1


def test_custom_fill_supports_categorical_columns_and_rejects_all_missing_mode():
    frame = pd.DataFrame({"label": pd.Series(["north", None, "south"], dtype="category")})
    filled, count = fill_missing(frame, ["label"], "custom", "unknown")
    assert count == 1
    assert filled.loc[1, "label"] == "unknown"
    assert "unknown" in filled["label"].cat.categories

    all_missing = pd.DataFrame({"empty": [None, None]})
    with pytest.raises(ValueError, match="no finite, non-missing values"):
        fill_missing(all_missing, ["empty"], "mode")


def test_infinite_values_are_flagged_and_handled():
    import numpy as np

    frame = pd.DataFrame({"value": [1.0, 2.0, 3.0, 4.0, np.inf, -np.inf]})
    clipped, changed = handle_outliers(frame, ["value"], "clip")
    assert changed == 2
    assert np.isfinite(clipped["value"]).all()
    removed, changed = handle_outliers(frame, ["value"], "remove")
    assert changed == 2
    assert len(removed) == 4


def test_numeric_imputation_ignores_infinity_when_estimating_mean():
    import numpy as np

    frame = pd.DataFrame({"value": [1.0, 2.0, np.inf, None]})
    filled, count = fill_missing(frame, ["value"], "mean")
    assert count == 1
    assert filled.loc[3, "value"] == 1.5
