from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd
from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_home_page_renders_without_streamlit_exceptions():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert [metric.label for metric in app.metric] == ["Rows", "Columns", "Quality score", "Memory"]


def test_sidebar_logo_intrinsic_size_fits_sidebar_width():
    svg = ET.parse(PROJECT_ROOT / "assets" / "datalens-logo.svg").getroot()
    assert svg.attrib["width"] == "220"
    assert svg.attrib["height"] == "55"
    assert svg.attrib["viewBox"] == "0 0 720 180"


def test_navigation_renders_quality_page():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="navigation").set_value("Data Quality").run()
    assert not app.exception
    assert any(title.value == "Data quality" for title in app.title)


def test_cleaning_action_shows_success_after_refresh():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="navigation").set_value("Data Cleaning").run()
    app.multiselect(key="fill_cols").set_value(["customer_rating"])
    app.get("form_submit_button")[0].click().run()
    assert not app.exception
    assert any(message.value == "Filled 3 missing value(s)." for message in app.success)


def test_every_navigation_page_renders_without_exceptions():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=45).run()
    for page in [
        "Dataset Overview", "Data Quality", "Data Cleaning", "Exploratory Analysis",
        "Visualizations", "Intelligent Insights", "Download Reports", "About", "Home",
    ]:
        app.radio(key="navigation").set_value(page).run()
        assert not app.exception, f"Page failed to render: {page}"


def test_dark_theme_renders_with_dark_control_styles():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    app.selectbox(key="theme_mode").set_value("Dark").run()
    assert not app.exception
    css_blocks = [element.value for element in app.markdown if "color-scheme" in element.value]
    assert css_blocks and "color-scheme: dark" in css_blocks[-1]
    assert "#151D2E" in css_blocks[-1]


def test_remove_missing_rows_ui_reports_remaining_missing_cells():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="navigation").set_value("Data Cleaning").run()
    app.get("form_submit_button")[1].click().run()
    assert not app.exception
    assert int(app.session_state["working_df"].isna().sum().sum()) == 0
    assert any("0 missing cell(s) remain" in item.value for item in app.success)


def test_cleaning_undo_and_reset_restore_previous_frames():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="navigation").set_value("Data Cleaning").run()
    original = app.session_state["original_df"].copy(deep=True)
    assert original.duplicated().any()

    app.get("form_submit_button")[2].click().run()
    assert len(app.session_state["working_df"]) < len(original)
    app.get("button")[0].click().run()
    pd.testing.assert_frame_equal(app.session_state["working_df"], original)

    app.get("form_submit_button")[2].click().run()
    assert len(app.session_state["working_df"]) < len(original)
    app.get("button")[1].click().run()
    pd.testing.assert_frame_equal(app.session_state["working_df"], original)
    assert not app.session_state["cleaning_history"]
