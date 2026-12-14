import pandas as pd

from datalens.insights import generate_insights
from datalens.reports import (_key_findings_flowables, _preferred_categorical_column,
                              _preferred_numeric_column, build_pdf_report)
from datalens.samples import make_business_sales, make_ecommerce, make_student_performance


def test_rule_insights_are_nonempty_and_cautious(sample_frame):
    findings = generate_insights(sample_frame)
    assert findings
    assert any("correlation" in item.lower() or "missing" in item.lower() for item in findings)
    assert all("causes" not in item.lower() for item in findings)


def test_synthetic_samples_have_expected_shape_and_quality_signals():
    sales = make_business_sales()
    student = make_student_performance()
    ecommerce = make_ecommerce()
    assert len(sales) > 100 and len(student) > 100 and len(ecommerce) > 100
    assert sales.duplicated().any()
    assert student["study_hours_per_day"].dtype == object
    assert {"order_date", "order_value", "category"}.issubset(ecommerce.columns)


def test_pdf_report_is_generated():
    pdf = build_pdf_report(make_business_sales(), "Business sales demo", ["Removed 1 duplicate row."])
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 5000


def test_trend_insight_uses_date_ordered_observations():
    import pandas as pd

    frame = pd.DataFrame({
        "day": pd.date_range("2025-01-01", periods=12, freq="D").astype(str),
        "sales": list(range(1, 7)) + list(range(30, 36)),
    })
    findings = generate_insights(frame)
    assert any("median daily" in item and "descriptive comparison" in item for item in findings)


def test_single_extreme_outlier_does_not_create_a_trend_claim():
    import pandas as pd

    values = [100.0] * 11 + [50_000.0]
    frame = pd.DataFrame({
        "order_date": pd.date_range("2025-01-01", periods=len(values)).strftime("%Y-%m-%d"),
        "sales": values,
    })
    findings = generate_insights(frame)
    assert not any("second half" in item for item in findings)
    assert any("50,000" in item for item in findings)


def test_pdf_keeps_findings_heading_with_first_finding_and_avoids_id_distribution():
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import KeepTogether, Paragraph

    styles = getSampleStyleSheet()
    blocks = _key_findings_flowables(
        [Paragraph("First finding", styles["BodyText"])],
        Paragraph("Key findings", styles["Heading2"]),
    )
    assert isinstance(blocks[0], KeepTogether)
    frame = pd.DataFrame({
        "sale_id": [f"S-{index}" for index in range(20)],
        "product": ["Notebook", "Pen", "Folder", "Pencil"] * 5,
        "region": ["North", "South"] * 10,
        "order_number": range(20),
        "revenue": list(range(1, 21)),
    })
    assert _preferred_categorical_column(frame) == "product"
    assert _preferred_numeric_column(frame) == "revenue"
    assert build_pdf_report(frame, "Formatted report").startswith(b"%PDF")


def test_pdf_report_handles_categorical_column_with_missing_values():
    import pandas as pd

    frame = pd.DataFrame({
        "segment": pd.Series(["A", None, "B", "A"], dtype="category"),
        "amount": [1.0, 2.0, 3.0, 4.0],
    })
    pdf = build_pdf_report(frame, "Category with missing values")
    assert pdf.startswith(b"%PDF")


def test_numeric_identifier_strings_do_not_create_false_date_trends():
    import pandas as pd

    frame = pd.DataFrame({"key": [str(year) for year in range(2000, 2012)],
                          "measure": [1, 2, 3, 4, 5, 6, 20, 21, 22, 23, 24, 25]})
    findings = generate_insights(frame)
    assert not any("daily average" in item for item in findings)
