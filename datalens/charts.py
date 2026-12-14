"""Interactive Plotly chart factories with basic input validation."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .analysis import is_date_like_column, is_identifier_column


PALETTE = ["#6658F5", "#16A89A", "#F59E0B", "#EF6A75", "#4184F4", "#8B5CF6", "#25A98E"]


def recommended_charts(frame: pd.DataFrame) -> list[str]:
    numeric_columns = [column for column in frame.select_dtypes(include=["number"]).columns
                       if not is_identifier_column(frame, column)]
    text_columns = list(frame.select_dtypes(include=["object", "category", "bool", "string"]).columns)
    temporal_text = [column for column in text_columns if is_date_like_column(frame, column)]
    categorical_columns = [column for column in text_columns
                           if column not in temporal_text and not is_identifier_column(frame, column)]
    numeric = len(numeric_columns)
    categorical = len(categorical_columns)
    temporal = len(frame.select_dtypes(include=["datetime", "datetimetz"]).columns) + len(temporal_text)
    options = []
    if numeric:
        options.extend(["Histogram", "Box plot"])
    if categorical:
        options.extend(["Bar chart", "Pie chart"])
    if numeric >= 2:
        options.extend(["Scatter plot", "Correlation heatmap"])
    if temporal and numeric:
        options.append("Line chart")
    return list(dict.fromkeys(options))


def build_chart(frame: pd.DataFrame, chart_type: str, x: str | None = None, y: str | None = None,
                color: str | None = None, template: str = "plotly_white") -> go.Figure:
    if frame.empty:
        raise ValueError("There are no rows to chart.")
    if chart_type == "Correlation heatmap":
        numeric = frame.select_dtypes(include=["number"])
        if numeric.shape[1] < 2:
            raise ValueError("A correlation heatmap needs at least two numeric columns.")
        corr = numeric.corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                        aspect="auto", title="Numeric correlation matrix", template=template)
    else:
        if x not in frame.columns and chart_type not in {"Histogram", "Box plot"}:
            raise ValueError("Choose a valid x-axis column.")
        if chart_type in {"Bar chart", "Line chart", "Scatter plot"} and y not in frame.columns:
            raise ValueError(f"{chart_type} needs a valid y-axis column.")
        if chart_type == "Bar chart":
            fig = px.bar(frame, x=x, y=y, color=color if color in frame.columns else None,
                         color_discrete_sequence=PALETTE, title=f"{y or 'Count'} by {x}", template=template)
        elif chart_type == "Line chart":
            fig = px.line(frame, x=x, y=y, color=color if color in frame.columns else None,
                          markers=True, color_discrete_sequence=PALETTE, title=f"{y} over {x}", template=template)
        elif chart_type == "Pie chart":
            if x not in frame.columns:
                raise ValueError("Choose a valid category column.")
            counts = frame[x].astype("string").fillna("(missing)").value_counts().head(15)
            fig = px.pie(names=counts.index, values=counts.values, hole=0.48,
                         color_discrete_sequence=PALETTE, title=f"Distribution of {x} (top 15)", template=template)
        elif chart_type == "Scatter plot":
            if not pd.api.types.is_numeric_dtype(frame[y]):
                raise ValueError("The scatter plot y-axis must be numeric.")
            fig = px.scatter(frame, x=x, y=y, color=color if color in frame.columns else None,
                             color_discrete_sequence=PALETTE, opacity=0.78, title=f"{y} vs {x}", template=template)
        elif chart_type == "Histogram":
            column = y if y in frame.columns else x
            if column not in frame.columns or not pd.api.types.is_numeric_dtype(frame[column]):
                raise ValueError("Choose a numeric column for a histogram.")
            color_group = color if color in frame.columns else (x if x in frame.columns and x != column else None)
            fig = px.histogram(frame, x=column, color=color_group,
                               color_discrete_sequence=PALETTE, marginal="box", title=f"Distribution of {column}", template=template)
        elif chart_type == "Box plot":
            column = y or x
            if column not in frame.columns or not pd.api.types.is_numeric_dtype(frame[column]):
                raise ValueError("Choose a numeric column for a box plot.")
            fig = px.box(frame, x=x if x != column else None, y=column,
                         color=color if color in frame.columns and color != column else None,
                         color_discrete_sequence=PALETTE, points="outliers", title=f"Spread of {column}", template=template)
        else:
            raise ValueError("Unsupported chart type.")
    fig.update_layout(margin=dict(l=24, r=24, t=68, b=28), legend_title_text="", font=dict(family="Inter, Arial, sans-serif"))
    return fig
