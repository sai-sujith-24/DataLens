"""DataLens — an approachable, privacy-minded data analysis dashboard."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import plotly.io as pio
import streamlit as st

from datalens.analysis import (column_profile, correlation_matrix, descriptive_statistics,
                               filter_frame, format_memory_usage, frequency_table,
                               is_identifier_column)
from datalens.charts import build_chart, recommended_charts
from datalens.cleaning import (convert_column, drop_columns, fill_missing, handle_outliers,
                               remove_duplicates, remove_missing_rows, rename_column)
from datalens.insights import generate_insights
from datalens.io import read_dataset, to_csv_bytes, to_excel_bytes
from datalens.quality import analyze_quality
from datalens.reports import build_pdf_report
from datalens.samples import make_business_sales, make_ecommerce, make_student_performance

APP_ROOT = Path(__file__).parent
SAMPLE_FACTORIES = {
    "Business sales": make_business_sales,
    "Student performance": make_student_performance,
    "E-commerce orders": make_ecommerce,
}

st.set_page_config(page_title="DataLens | Intelligent Data Analysis", page_icon="🔎", layout="wide",
                   initial_sidebar_state="expanded")


def apply_theme(theme: str) -> None:
    """Apply small visual refinements while respecting Streamlit's theme setting."""
    dark = theme == "Dark"
    bg = "#0D1220" if dark else "#F6F7FB"
    surface = "#151D2E" if dark else "#FFFFFF"
    ink = "#EDF1FA" if dark else "#172033"
    muted = "#A8B2C5" if dark else "#68738A"
    border = "#263147" if dark else "#E8EAF1"
    accent = "#A39AFF" if dark else "#6558F5"
    control_bg = "#1D273A" if dark else "#FFFFFF"
    control_hover = "#27334A" if dark else "#F7F8FC"
    st.markdown(f"""
    <style>
      .stApp {{ background: {bg}; color: {ink}; color-scheme: {"dark" if dark else "light"}; }}
      [data-testid="stSidebar"] {{ background: {surface}; border-right: 1px solid {border}; }}
      [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{ background: {bg}; }}
      [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
      [data-testid="stMarkdownContainer"] li, label, [data-testid="stCaptionContainer"] {{ color: {ink}; }}
      [data-baseweb="select"] > div, [data-testid="stTextInput"] input,
      [data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea {{
        background: {control_bg}; color: {ink}; border-color: {border};
      }}
      [data-testid="stFileUploaderDropzone"] {{ background: {control_bg}; border-color: {border}; }}
      [data-testid="stTabs"] button {{ color: {ink}; }}
      [data-testid="stRadio"] label {{ color: {ink}; }}
      [data-testid="stMetric"] {{ background: {surface}; border: 1px solid {border}; padding: 16px 18px; border-radius: 14px; }}
      [data-testid="stMetricLabel"] {{ color: {muted}; }}
      [data-testid="stMetricValue"] {{ color: {ink}; font-weight: 700; }}
      .dl-brand {{ font-size: 1.18rem; font-weight: 800; letter-spacing: -.035em; color: {ink}; margin: .05rem 0 .8rem; }}
      .dl-brand span {{ color: {accent}; }}
      .dl-eyebrow {{ color: {accent}; text-transform: uppercase; letter-spacing: .13em; font-size: .72rem; font-weight: 750; }}
      .dl-hero {{ background: linear-gradient(125deg, {surface}, {bg}); border: 1px solid {border}; border-radius: 22px; padding: 28px 30px; margin: .2rem 0 1.15rem; }}
      .dl-hero h1 {{ margin: .25rem 0 .45rem; letter-spacing: -.045em; }}
      .dl-hero p {{ color: {muted}; max-width: 760px; margin-bottom: 0; }}
      .dl-foot {{ color: {muted}; font-size: .8rem; }}
      .stButton > button, .stDownloadButton > button {{ border-radius: 10px; font-weight: 650; }}
      .stButton > button:hover, .stDownloadButton > button:hover {{ background: {control_hover}; border-color: {accent}; }}
      div[data-testid="stForm"] {{ border: 1px solid {border}; border-radius: 14px; padding: 16px; background: {surface}; }}
      h2, h3 {{ letter-spacing: -.025em; }}
    </style>
    """, unsafe_allow_html=True)


def set_dataset(frame: pd.DataFrame, name: str, token: str) -> None:
    st.session_state.original_df = frame.copy(deep=True)
    st.session_state.working_df = frame.copy(deep=True)
    st.session_state.dataset_name = name
    st.session_state.dataset_token = token
    st.session_state.cleaning_history = []
    st.session_state.undo_stack = []


def commit_cleaning(new_frame: pd.DataFrame, message: str) -> None:
    st.session_state.undo_stack.append(st.session_state.working_df.copy(deep=True))
    st.session_state.working_df = new_frame.copy(deep=True)
    st.session_state.cleaning_history.append(message)


def rerun_with_success(message: str) -> None:
    """Keep a success message visible after refreshing the working DataFrame."""
    st.session_state["_datalens_flash_success"] = message
    st.rerun()


def metric_row(frame: pd.DataFrame) -> None:
    quality = analyze_quality(frame)
    memory = format_memory_usage(frame.memory_usage(index=True, deep=True).sum())
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{len(frame):,}")
    c2.metric("Columns", f"{len(frame.columns):,}")
    c3.metric("Quality score", f"{quality['score']}/100")
    c4.metric("Memory", memory)


def show_home(frame: pd.DataFrame) -> None:
    st.markdown('<div class="dl-hero"><div class="dl-eyebrow">A clearer view of your data</div><h1>Analysis, without the busywork.</h1><p>Upload a dataset, review its quality, make reversible cleaning changes, explore patterns and export a polished report — all from one private workspace.</p></div>', unsafe_allow_html=True)
    metric_row(frame)
    st.write("")
    left, right = st.columns([1.35, 1])
    with left:
        st.subheader("Start with your dataset")
        st.dataframe(frame.head(8), width="stretch", hide_index=True)
    with right:
        st.subheader("Your analysis workspace")
        st.markdown("""
        **01 · Understand** — review types, missing values, duplicates and potential outliers.

        **02 · Improve** — apply cleaning operations one at a time, undo them, or reset to the original.

        **03 · Explore** — filter rows, compare groups and build interactive charts.

        **04 · Share** — export cleaned CSV / Excel data or a PDF summary.
        """)
        st.info("Choose a demo dataset or upload CSV / Excel in the sidebar. The demo files are synthetic.", icon="💡")
    st.caption("DataLens uses local Python statistics and has no external AI or analytics API calls.")


def show_overview(frame: pd.DataFrame) -> None:
    st.title("Dataset overview")
    st.caption(f"Currently analyzing **{st.session_state.dataset_name}**")
    metric_row(frame)
    st.subheader("Preview")
    row_count = min(len(frame), 100)
    st.dataframe(frame.head(row_count), width="stretch", hide_index=True, height=360)
    st.caption(f"Showing {row_count:,} of {len(frame):,} rows. Preview is limited to keep the page responsive.")
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader("Column profile")
        st.dataframe(column_profile(frame), width="stretch", hide_index=True)
    with right:
        st.subheader("Storage and shape")
        st.write(f"**Shape:** {len(frame):,} rows × {len(frame.columns):,} columns")
        st.write(f"**Memory:** {format_memory_usage(frame.memory_usage(index=True, deep=True).sum())}")
        st.write("**Data types**")
        type_counts = frame.dtypes.astype(str).value_counts().rename_axis("Type").reset_index(name="Columns")
        st.dataframe(type_counts, hide_index=True, width="stretch")
        if len(frame.columns) > 30:
            st.info("The PDF column profile lists the first 30 columns to keep the report readable.")


def show_quality(frame: pd.DataFrame) -> None:
    st.title("Data quality")
    report = analyze_quality(frame)
    score = report["score"]
    st.progress(score, text=f"Data quality heuristic: {score}/100")
    st.caption(report["score_note"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Missing cells", f"{report['missing_cells']:,}")
    c2.metric("Duplicate rows", f"{report['duplicate_rows']:,}")
    c3.metric("Potential outliers", f"{report['outlier_cells']:,}")
    c4.metric("Likely type issues", f"{len(report['inconsistent_columns']):,}")
    st.subheader("Missing values by column")
    missing = report["missing_by_column"]
    missing_table = missing[missing > 0].sort_values(ascending=False).rename_axis("Column").reset_index(name="Missing")
    if missing_table.empty:
        st.success("No missing values detected.")
    else:
        st.dataframe(missing_table, width="stretch", hide_index=True)
    left, right = st.columns(2)
    with left:
        st.subheader("Potential numeric outliers")
        outlier_table = pd.DataFrame([{"Column": key, "IQR outliers": value} for key, value in report["outlier_counts"].items() if value])
        if outlier_table.empty:
            st.write("No IQR outliers detected in numeric columns.")
        else:
            st.dataframe(outlier_table, width="stretch", hide_index=True)
    with right:
        st.subheader("Likely type inconsistencies")
        if report["inconsistent_columns"]:
            st.write(", ".join(report["inconsistent_columns"]))
        else:
            st.write("No text columns looked predominantly numeric or date-like.")
    st.subheader("Suggested review")
    for suggestion in report["suggestions"]:
        st.write("• " + suggestion.replace("**", ""))


def _parse_custom_value(frame: pd.DataFrame, column: str, raw: str):
    if pd.api.types.is_numeric_dtype(frame[column]):
        try:
            return float(raw)
        except ValueError as exc:
            raise ValueError(f"Enter a numeric custom value for '{column}'.") from exc
    return raw


def show_cleaning(frame: pd.DataFrame) -> None:
    st.title("Data cleaning")
    st.caption("Every action creates a new working copy. Use Undo or Reset at any time.")
    action_col, undo_col, reset_col = st.columns([2, 1, 1])
    action_col.metric("Cleaning operations this session", len(st.session_state.cleaning_history))
    if undo_col.button("↶ Undo last", disabled=not st.session_state.undo_stack, width="stretch"):
        st.session_state.working_df = st.session_state.undo_stack.pop()
        if st.session_state.cleaning_history:
            st.session_state.cleaning_history.pop()
        rerun_with_success("Last cleaning operation undone.")
    if reset_col.button("Reset all", width="stretch"):
        st.session_state.working_df = st.session_state.original_df.copy(deep=True)
        st.session_state.undo_stack = []
        st.session_state.cleaning_history = []
        rerun_with_success("Restored the original dataset.")
    tabs = st.tabs(["Missing values & duplicates", "Outliers", "Columns & types"])
    with tabs[0]:
        with st.form("fill_missing_form"):
            st.markdown("**Fill missing values**")
            missing_columns = frame.columns[frame.isna().any()].tolist()
            selected = st.multiselect("Columns to fill", missing_columns, key="fill_cols")
            method = st.selectbox("Fill method", ["mean", "median", "mode", "custom"], key="fill_method")
            custom = st.text_input("Custom value (used with custom method)", key="fill_custom")
            submitted = st.form_submit_button("Apply fill", type="primary")
            if submitted:
                try:
                    if method == "custom" and selected:
                        # Numeric columns can use different values, so fail clearly when mixed.
                        values = {_parse_custom_value(frame, col, custom) for col in selected}
                        if len(values) > 1:
                            raise ValueError("For mixed column types, apply custom values one column at a time.")
                        value = next(iter(values), custom)
                    else:
                        value = custom
                    cleaned, count = fill_missing(frame, selected, method, value)
                    commit_cleaning(cleaned, f"Filled {count:,} missing value(s) in {', '.join(selected)} using {method}.")
                    rerun_with_success(f"Filled {count:,} missing value(s).")
                except Exception as exc:
                    st.error(str(exc))
        with st.form("drop_missing_form"):
            st.markdown("**Remove incomplete rows**")
            selected = st.multiselect("Consider missing values in these columns (leave blank for all columns)", list(frame.columns), key="drop_na_cols")
            submitted = st.form_submit_button("Remove rows with missing values")
            if submitted:
                try:
                    cleaned, count = remove_missing_rows(frame, selected or None)
                    commit_cleaning(cleaned, f"Removed {count:,} row(s) with missing values.")
                    remaining_missing = int(cleaned.isna().sum().sum())
                    rerun_with_success(f"Removed {count:,} row(s) containing missing values; {remaining_missing:,} missing cell(s) remain.")
                except Exception as exc:
                    st.error(str(exc))
        with st.form("duplicates_form"):
            st.markdown("**Remove duplicate records**")
            keep = st.selectbox("Keep which duplicate", ["first", "last"])
            submitted = st.form_submit_button("Remove duplicates")
            if submitted:
                cleaned, count = remove_duplicates(frame, keep)
                commit_cleaning(cleaned, f"Removed {count:,} duplicate row(s), kept the {keep} record.")
                rerun_with_success(f"Removed {count:,} duplicate row(s).")
    with tabs[1]:
        numeric_columns = frame.select_dtypes(include=["number"]).columns.tolist()
        st.info("Potential outliers are values outside the 1.5×IQR range. Review them before changing data.")
        with st.form("outlier_form"):
            selected = st.multiselect("Numeric columns", numeric_columns, key="outlier_cols")
            method = st.selectbox("Action", ["clip", "remove"], format_func=lambda x: "Clip to IQR bounds" if x == "clip" else "Remove rows containing outliers")
            submitted = st.form_submit_button("Apply outlier handling", type="primary")
            if submitted:
                try:
                    cleaned, count = handle_outliers(frame, selected, method)
                    text = "clipped" if method == "clip" else "removed rows for"
                    commit_cleaning(cleaned, f"{text} {count:,} potential IQR outlier value(s) in {', '.join(selected)}.")
                    rerun_with_success(f"Handled {count:,} potential outlier value(s).")
                except Exception as exc:
                    st.error(str(exc))
    with tabs[2]:
        st.markdown("**Rename a column**")
        with st.form("rename_form"):
            column = st.selectbox("Column to rename", list(frame.columns), key="rename_column")
            new_name = st.text_input("New name")
            submitted = st.form_submit_button("Rename column")
            if submitted:
                try:
                    cleaned = rename_column(frame, column, new_name)
                    commit_cleaning(cleaned, f"Renamed column '{column}' to '{new_name.strip()}'.")
                    rerun_with_success("Column renamed.")
                except Exception as exc:
                    st.error(str(exc))
        st.markdown("**Remove columns**")
        with st.form("drop_columns_form"):
            selected = st.multiselect("Columns to remove", list(frame.columns), key="remove_columns")
            submitted = st.form_submit_button("Remove selected columns")
            if submitted:
                try:
                    cleaned = drop_columns(frame, selected)
                    commit_cleaning(cleaned, f"Removed column(s): {', '.join(selected)}.")
                    rerun_with_success(f"Removed {len(selected)} column(s).")
                except Exception as exc:
                    st.error(str(exc))
        st.markdown("**Convert a column type**")
        with st.form("convert_type_form"):
            column = st.selectbox("Column to convert", list(frame.columns), key="convert_column")
            target = st.selectbox("Convert to", ["numeric", "datetime", "text", "category"])
            submitted = st.form_submit_button("Convert type")
            if submitted:
                try:
                    cleaned = convert_column(frame, column, target)
                    commit_cleaning(cleaned, f"Converted '{column}' to {target}.")
                    rerun_with_success(f"Converted '{column}' to {target}.")
                except Exception as exc:
                    st.error(str(exc))
    st.subheader("Original and current preview")
    before, after = st.columns(2)
    with before:
        st.caption(f"Original · {len(st.session_state.original_df):,} rows")
        st.dataframe(st.session_state.original_df.head(8), width="stretch", hide_index=True)
    with after:
        st.caption(f"Current · {len(frame):,} rows")
        st.dataframe(frame.head(8), width="stretch", hide_index=True)
    if st.session_state.cleaning_history:
        with st.expander("Cleaning history"):
            for item in st.session_state.cleaning_history:
                st.write("• " + item)


def show_exploration(frame: pd.DataFrame, theme: str) -> None:
    st.title("Exploratory analysis")
    st.caption("Summaries describe the rows currently in the cleaned dataset.")
    numeric = frame.select_dtypes(include=["number"])
    categorical = frame.select_dtypes(include=["object", "category", "bool", "string"])
    a, b = st.columns(2)
    with a:
        st.subheader("Numerical columns")
        if numeric.shape[1]:
            st.dataframe(numeric.describe().transpose().reset_index(names="Column"), width="stretch")
        else:
            st.info("No numeric columns detected.")
    with b:
        st.subheader("Categorical columns")
        if categorical.shape[1]:
            cat_rows = []
            for column in categorical.columns:
                top = frame[column].mode(dropna=True)
                cat_rows.append({"Column": column, "Unique": frame[column].nunique(dropna=True), "Most common": str(top.iloc[0]) if len(top) else "—", "Frequency": int(frame[column].value_counts(dropna=True).iloc[0]) if frame[column].notna().any() else 0})
            st.dataframe(pd.DataFrame(cat_rows), width="stretch", hide_index=True)
        else:
            st.info("No categorical columns detected.")
    with st.expander("Full descriptive statistics"):
        st.dataframe(descriptive_statistics(frame), width="stretch", hide_index=True)
    st.divider()
    st.subheader("Filter rows")
    with st.form("filter_form"):
        col1, col2 = st.columns([1, 1])
        filter_column = col1.selectbox("Column", list(frame.columns), key="filter_col")
        series = frame[filter_column]
        is_num = pd.api.types.is_numeric_dtype(series)
        operators = ["equals", "contains", "is missing", "is not missing"]
        if is_num:
            operators = ["equals", "greater than", "less than", "is missing", "is not missing"]
        operator = col2.selectbox("Condition", operators, key="filter_operator")
        if operator in {"is missing", "is not missing"}:
            value = None
        elif operator == "equals" and not is_num:
            choices = series.dropna().astype(str).unique().tolist()[:100]
            value = st.selectbox("Value", choices if choices else [""], key="filter_value_select")
        elif is_num:
            defaults = pd.to_numeric(series, errors="coerce").dropna()
            value = st.number_input("Value", value=float(defaults.median()) if len(defaults) else 0.0, key="filter_numeric_value")
        else:
            value = st.text_input("Contains", key="filter_text_value")
        submitted = st.form_submit_button("Apply filter")
    filtered = frame
    if submitted:
        try:
            filtered = filter_frame(frame, filter_column, operator, value)
            st.success(f"Filter returned {len(filtered):,} of {len(frame):,} rows.")
        except Exception as exc:
            st.error(str(exc))
    if len(filtered) != len(frame):
        st.dataframe(filtered.head(500), width="stretch", hide_index=True)
    st.divider()
    left, right = st.columns(2)
    with left:
        st.subheader("Category frequency")
        choices = list(frame.columns)
        category_col = st.selectbox("Column for frequency table", choices, key="frequency_col")
        st.dataframe(frequency_table(frame, category_col).head(25), width="stretch", hide_index=True)
    with right:
        st.subheader("Group-by summary")
        group_col = st.selectbox("Group rows by", list(frame.columns), key="group_col")
        aggregatable = list(frame.select_dtypes(include=["number"]).columns)
        if aggregatable:
            value_col = st.selectbox("Summarize numeric column", aggregatable, key="group_value_col")
            aggregate = st.selectbox("Statistic", ["mean", "sum", "median", "count"])
            grouped = frame.groupby(group_col, dropna=False)[value_col].agg(aggregate).reset_index(name=f"{aggregate}_{value_col}")
            st.dataframe(grouped.sort_values(grouped.columns[-1], ascending=False).head(30), width="stretch", hide_index=True)
        else:
            st.info("Group counts are available once a numeric column is present.")
    corr = correlation_matrix(frame)
    if not corr.empty:
        st.subheader("Correlation matrix")
        st.dataframe(corr.style.format("{:.2f}").background_gradient(cmap="RdBu_r", vmin=-1, vmax=1), width="stretch")


def show_visualizations(frame: pd.DataFrame, theme: str) -> None:
    st.title("Visualizations")
    suggestions = recommended_charts(frame)
    if suggestions:
        st.info("Suggested charts for this dataset: " + " · ".join(suggestions))
    else:
        st.info("Add at least one numeric or categorical field to create a chart.")
    chart_options = ["Bar chart", "Line chart", "Pie chart", "Scatter plot", "Histogram", "Box plot", "Correlation heatmap"]
    chart_type = st.selectbox("Chart type", chart_options, index=chart_options.index(suggestions[0]) if suggestions else 0)
    all_columns = list(frame.columns)
    numeric = [column for column in frame.select_dtypes(include=["number"]).columns
               if not is_identifier_column(frame, column)]
    cat_or_dates = [column for column in frame.select_dtypes(include=["object", "category", "bool", "string", "datetime", "datetimetz"]).columns
                    if not is_identifier_column(frame, column)]
    if not numeric:
        numeric = list(frame.select_dtypes(include=["number"]).columns)
    if not cat_or_dates:
        cat_or_dates = list(frame.select_dtypes(include=["object", "category", "bool", "string", "datetime", "datetimetz"]).columns)
    color_options = ["None"] + all_columns
    if chart_type == "Correlation heatmap":
        x = y = None
    elif chart_type in {"Histogram", "Box plot"}:
        y = st.selectbox("Numeric column", numeric, key="chart_num_col") if numeric else None
        x = st.selectbox("Optional category", ["None"] + cat_or_dates, key="chart_optional_cat")
        if x == "None":
            x = None
    else:
        x_options = cat_or_dates or all_columns
        x = st.selectbox("X axis / category", x_options, key="chart_x")
        if chart_type in {"Bar chart", "Line chart", "Scatter plot"}:
            y_options = numeric or all_columns
            y = st.selectbox("Y axis", y_options, key="chart_y")
        else:
            y = None
    color = st.selectbox("Color group", color_options, key="chart_color")
    if color == "None":
        color = None
    template = "plotly_dark" if theme == "Dark" else "plotly_white"
    try:
        fig = build_chart(frame, chart_type, x=x, y=y, color=color, template=template)
        st.plotly_chart(fig, width="stretch")
        st.download_button("Download chart as interactive HTML", pio.to_html(fig, full_html=True, include_plotlyjs=True).encode("utf-8"),
                           file_name="datalens_chart.html", mime="text/html")
    except Exception as exc:
        st.warning(str(exc))


def show_insights(frame: pd.DataFrame) -> None:
    st.title("Intelligent insights")
    st.caption("These rule-based findings use descriptive statistics and are generated locally. They do not infer causation.")
    with st.spinner("Reviewing distributions, quality signals and correlations…"):
        findings = generate_insights(frame)
    st.subheader(f"{len(findings)} findings")
    for index, finding in enumerate(findings, start=1):
        st.markdown(f"**{index:02d}** · {finding}")
    st.info("Treat outlier and correlation findings as prompts for investigation. Validate definitions and context before making decisions.")


def show_downloads(frame: pd.DataFrame) -> None:
    st.title("Download reports")
    st.caption("Exports are built in memory from the current cleaned dataset.")
    st.subheader("Cleaned dataset")
    st.write(f"Current shape: {len(frame):,} rows × {len(frame.columns):,} columns")
    c1, c2 = st.columns(2)
    stem = Path(st.session_state.dataset_name).stem.replace(" ", "_").lower() or "dataset"
    c1.download_button("Download cleaned CSV", to_csv_bytes(frame), file_name=f"{stem}_cleaned.csv", mime="text/csv", width="stretch")
    c2.download_button("Download cleaned Excel", to_excel_bytes(frame), file_name=f"{stem}_cleaned.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    st.divider()
    st.subheader("PDF analysis report")
    st.write("The report includes an overview, quality checks and scoring formula, column profile, numeric summary, rule-based findings, cleaning history and static charts.")
    try:
        with st.spinner("Preparing your report…"):
            pdf = build_pdf_report(frame, st.session_state.dataset_name, st.session_state.cleaning_history)
        st.download_button("Download PDF report", pdf, file_name=f"{stem}_analysis_report.pdf", mime="application/pdf", type="primary")
        st.caption(f"PDF ready · {len(pdf) / 1024:.0f} KB")
    except Exception as exc:
        st.error(f"Could not generate the report: {exc}")


def show_about() -> None:
    st.title("About DataLens")
    st.markdown("""
    **DataLens** turns common dataset review tasks into a guided, visual workflow. It is built with Python, Streamlit, Pandas, NumPy, Plotly, ReportLab and OpenPyXL.

    ### Privacy by design
    Dataset processing happens in the running Python process. DataLens does not call external AI APIs or send datasets to third-party analytics services. Local uploads are read in memory; the app does not persist uploaded files. If you deploy a public instance, its server still processes visitor uploads, so deploy only where you can manage access and retention responsibly.

    ### How the score works
    The displayed heuristic starts at 100 and subtracts weighted rates for missing cells (40%), duplicate rows (30%), IQR outlier cells (20%) and likely type inconsistencies (10%). Each issue rate is normalized to the relevant cells, rows, numeric cells, or columns. It is useful for prioritizing review, not as a universal data-quality certification.

    ### Statistical limits
    Outlier flags use Tukey's 1.5×IQR rule. Correlation describes linear association only. Automated results can miss domain-specific problems and should be checked against source definitions and subject knowledge.
    """)
    st.caption("DataLens · Intelligent Data Analysis Dashboard · Open source student portfolio project")


# Sidebar controls and dataset loading.
with st.sidebar:
    logo_svg = (APP_ROOT / "assets" / "datalens-logo.svg").read_text(encoding="utf-8")
    logo_svg = logo_svg.replace("#172033", "#EDF1FA" if st.session_state.get("theme_mode") == "Dark" else "#172033")
    logo_svg = logo_svg.replace("#6558F5", "#A39AFF" if st.session_state.get("theme_mode") == "Dark" else "#6558F5")
    st.markdown(f'<div style="width:100%;max-width:220px;margin:0 0 8px;overflow:visible">{logo_svg}</div>', unsafe_allow_html=True)
    theme = st.selectbox("Appearance", ["Light", "Dark"], key="theme_mode")
    apply_theme(theme)
    st.divider()
    nav_items = ["Home", "Dataset Overview", "Data Quality", "Data Cleaning", "Exploratory Analysis",
                 "Visualizations", "Intelligent Insights", "Download Reports", "About"]
    page = st.radio("Workspace", nav_items, label_visibility="collapsed", key="navigation")
    st.divider()
    source = st.selectbox("Dataset", [*SAMPLE_FACTORIES.keys(), "Upload a file…"], key="dataset_source")
    upload = None
    if source == "Upload a file…":
        upload = st.file_uploader("Drop a CSV or Excel file here", type=["csv", "xlsx", "xlsm", "xls"],
                                  accept_multiple_files=False, help="Files are processed in memory and are not saved by DataLens.")
        st.caption("Maximum upload size: 100 MB")
    else:
        st.caption("Synthetic demo data · includes a few reviewable data-quality examples")

if source == "Upload a file…":
    if upload is not None:
        payload = upload.getvalue()
        token = hashlib.sha256(payload).hexdigest()
        if st.session_state.get("dataset_token") != token:
            try:
                frame_loaded = read_dataset(upload, upload.name)
                if len(frame_loaded) == 0:
                    st.warning("This dataset has headers but no data rows. You can still inspect the column layout.")
                set_dataset(frame_loaded, upload.name, token)
            except Exception as exc:
                st.error(str(exc))
                st.stop()
    elif "working_df" not in st.session_state or st.session_state.get("dataset_source_token") != "upload_pending":
        set_dataset(make_business_sales(), "Business sales demo", "sample:Business sales")
        st.session_state.dataset_source_token = "upload_pending"
else:
    desired_token = "sample:" + source
    if st.session_state.get("dataset_token") != desired_token:
        try:
            with st.spinner(f"Preparing {source.lower()} demo data…"):
                set_dataset(SAMPLE_FACTORIES[source](), f"{source} demo", desired_token)
        except Exception as exc:
            st.error(f"Could not load the sample dataset: {exc}")
            st.stop()

frame = st.session_state.working_df
if frame.shape[1] == 0:
    st.error("The current dataset has no columns. Load another file or choose a demo dataset.")
    st.stop()

flash_success = st.session_state.pop("_datalens_flash_success", None)
if flash_success:
    st.success(flash_success)

if page == "Home":
    show_home(frame)
elif page == "Dataset Overview":
    show_overview(frame)
elif page == "Data Quality":
    show_quality(frame)
elif page == "Data Cleaning":
    show_cleaning(frame)
elif page == "Exploratory Analysis":
    show_exploration(frame, theme)
elif page == "Visualizations":
    show_visualizations(frame, theme)
elif page == "Intelligent Insights":
    show_insights(frame)
elif page == "Download Reports":
    show_downloads(frame)
else:
    show_about()
