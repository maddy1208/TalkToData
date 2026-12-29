"""Automatic Plotly chart generation for TalkToData query results."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from modules.text_to_sql import is_id_like, is_ordinal_like

ACCENT_PRIMARY = "#f45b2a"
GRID_COLOR = "#f1f5f9"
AXIS_COLOR = "#e5e7eb"
INK_COLOR = "#111827"
MUTED_COLOR = "#6b7280"


@dataclass
class VisualizationResult:
    """Wrapper containing an optional Plotly figure and a short description."""

    figure: Optional[go.Figure]
    chart_type: str
    reason: str


def _choose_best_numeric(numeric_cols: List[str]) -> str:
    """Skip ID and ordinal columns like student_id or semester when better metrics exist."""
    strong = [c for c in numeric_cols if not is_id_like(c) and not is_ordinal_like(c)]
    if strong:
        return strong[0]
    non_id = [c for c in numeric_cols if not is_id_like(c)]
    return non_id[0] if non_id else numeric_cols[0]


def _choose_best_label(categorical_cols: List[str]) -> str:
    """Prefer readable names/categories over ID/SKU codes."""
    readable = [c for c in categorical_cols if not is_id_like(c)]
    if readable:
        for tok in ("name", "product", "region", "department", "program", "category", "item"):
            for col in readable:
                if tok in col.lower():
                    return col
        return readable[0]
    return categorical_cols[0]


def build_chart(df: pd.DataFrame, title: str = "") -> VisualizationResult:
    """Select and build a clean white + orange-red Plotly chart without duplicate titles."""
    if df is None or df.empty:
        return VisualizationResult(None, "none", "No rows returned to visualize.")

    if len(df) == 1 and len(df.columns) == 1:
        return VisualizationResult(
            None, "kpi", "Single scalar value — displayed as a numeric summary."
        )

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    categorical_cols = [c for c in df.columns if c not in numeric_cols]

    if not numeric_cols:
        return VisualizationResult(
            None, "table", "Result contains no numeric columns to chart."
        )

    y_col = _choose_best_numeric(numeric_cols)

    # Case 1: Category + numeric metric (bar chart)
    if categorical_cols:
        x_col = _choose_best_label(categorical_cols)
        plot_df = df.head(20).copy()
        fig = px.bar(
            plot_df,
            x=x_col,
            y=y_col,
            text_auto=".2s" if len(plot_df) <= 10 else False,
            color_discrete_sequence=[ACCENT_PRIMARY],
        )
        fig.update_traces(
            marker_line_width=0,
            marker_cornerradius=5,
            textposition="outside" if len(plot_df) <= 10 else "none",
            textfont=dict(color=MUTED_COLOR, size=11),
            cliponaxis=False,
            hovertemplate=f"<b>%{{x}}</b><br>{y_col}: %{{y:,.2f}}<extra></extra>",
        )
        fig.update_layout(xaxis_tickangle=-24 if len(plot_df) > 6 else 0)
        chart_type = "bar"
        reason = f"Bar chart comparing '{y_col}' across '{x_col}'."

    # Case 2: Two or more numeric columns (scatter plot)
    elif len(numeric_cols) >= 2:
        non_id_nums = [c for c in numeric_cols if not is_id_like(c)]
        x_col = non_id_nums[0] if len(non_id_nums) >= 2 else numeric_cols[0]
        y_col = non_id_nums[1] if len(non_id_nums) >= 2 else numeric_cols[1]
        fig = px.scatter(
            df.head(150),
            x=x_col,
            y=y_col,
            color_discrete_sequence=[ACCENT_PRIMARY],
        )
        fig.update_traces(
            marker=dict(size=9, opacity=0.88, line=dict(width=1.5, color="#ffffff")),
            hovertemplate=f"{x_col}: %{{x:,.2f}}<br>{y_col}: %{{y:,.2f}}<extra></extra>",
        )
        chart_type = "scatter"
        reason = f"Scatter plot comparing '{y_col}' against '{x_col}'."

    # Case 3: Single numeric column with multiple rows (histogram)
    else:
        fig = px.histogram(
            df,
            x=y_col,
            nbins=min(20, max(5, len(df) // 2)),
            color_discrete_sequence=[ACCENT_PRIMARY],
        )
        fig.update_traces(marker_line_color="#ffffff", marker_line_width=1)
        chart_type = "histogram"
        reason = f"Histogram displaying the distribution of '{y_col}'."

    fig.update_layout(
        template="plotly_white",
        height=350,
        autosize=True,
        margin=dict(l=48, r=24, t=28, b=58),
        font=dict(
            family="Plus Jakarta Sans, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
            color=INK_COLOR,
            size=12,
        ),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        title=None,
        xaxis=dict(
            showgrid=False,
            linecolor=AXIS_COLOR,
            linewidth=1,
            tickfont=dict(color=MUTED_COLOR, size=11),
            title_font=dict(color=MUTED_COLOR, size=12),
            automargin=True,
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            gridwidth=1,
            linecolor="rgba(0,0,0,0)",
            tickfont=dict(color=MUTED_COLOR, size=11),
            title_font=dict(color=MUTED_COLOR, size=12),
            zeroline=False,
            automargin=True,
        ),
        bargap=0.34,
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#111827",
            font=dict(color="#ffffff", size=12),
        ),
    )
    return VisualizationResult(figure=fig, chart_type=chart_type, reason=reason)
