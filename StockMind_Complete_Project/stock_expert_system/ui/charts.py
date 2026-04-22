"""
Chart utilities for the Streamlit dashboard.
Builds Plotly figures for price, RSI, MACD, and Bollinger Bands.
"""

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd


COLORS = {
    "BUY": "#00d4aa",
    "SELL": "#ff4d6d",
    "HOLD": "#ffd60a",
    "background": "#0d1117",
    "surface": "#161b22",
    "border": "#30363d",
    "text": "#e6edf3",
    "subtext": "#8b949e",
    "green": "#3fb950",
    "red": "#f85149",
    "blue": "#58a6ff",
    "purple": "#bc8cff",
    "orange": "#ffa657",
}

LAYOUT_BASE = dict(
    paper_bgcolor=COLORS["background"],
    plot_bgcolor=COLORS["surface"],
    font=dict(color=COLORS["text"], family="monospace"),
    margin=dict(l=10, r=10, t=40, b=10),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=COLORS["border"]),
    xaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
    yaxis=dict(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"]),
)


def build_main_chart(indicators: dict, ticker: str, decision: str) -> go.Figure:
    """
    4-panel chart: Candlestick + Bollinger Bands, Volume, RSI, MACD
    """
    close = indicators["_close_series"]
    rsi = indicators["_rsi_series"]
    macd = indicators["_macd_series"]
    signal = indicators["_signal_series"]
    upper_bb = indicators["_upper_bb"]
    lower_bb = indicators["_lower_bb"]
    mid_bb = indicators["_mid_bb"]
    sma20 = indicators["_sma20"]
    sma50 = indicators["_sma50"]

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        row_heights=[0.50, 0.15, 0.18, 0.17],
        vertical_spacing=0.02,
        subplot_titles=[
            f"{ticker} — Price & Bollinger Bands",
            "Volume",
            "RSI (14)",
            "MACD (12,26,9)",
        ],
    )

    # ── Row 1: Price + BB ──────────────────────────────────────────────────
    fig.add_trace(go.Scatter(
        x=upper_bb.index, y=upper_bb, name="Upper BB",
        line=dict(color=COLORS["purple"], width=1, dash="dot"),
        showlegend=True,
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=lower_bb.index, y=lower_bb, name="Lower BB",
        line=dict(color=COLORS["purple"], width=1, dash="dot"),
        fill="tonexty", fillcolor="rgba(188,140,255,0.06)",
        showlegend=True,
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=mid_bb.index, y=mid_bb, name="SMA20",
        line=dict(color=COLORS["orange"], width=1),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=sma50.index, y=sma50, name="SMA50",
        line=dict(color=COLORS["blue"], width=1, dash="dash"),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=close.index, y=close, name="Close",
        line=dict(color=COLORS[decision], width=2),
    ), row=1, col=1)

    # ── Row 2: Volume ──────────────────────────────────────────────────────
    vol_series = close.index
    fig.add_trace(go.Bar(
        x=vol_series,
        y=[indicators["volume"]] * len(vol_series),
        name="Volume",
        marker_color=COLORS[decision],
        opacity=0.5,
        showlegend=False,
    ), row=2, col=1)

    # ── Row 3: RSI ─────────────────────────────────────────────────────────
    fig.add_trace(go.Scatter(
        x=rsi.index, y=rsi, name="RSI",
        line=dict(color=COLORS["orange"], width=1.5),
    ), row=3, col=1)

    fig.add_hline(y=70, line_dash="dash", line_color=COLORS["red"],
                  line_width=1, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color=COLORS["green"],
                  line_width=1, row=3, col=1)
    fig.add_hrect(y0=30, y1=70, fillcolor="rgba(255,255,255,0.02)",
                  layer="below", line_width=0, row=3, col=1)

    # ── Row 4: MACD ────────────────────────────────────────────────────────
    histogram = macd - signal
    bar_colors = [COLORS["green"] if v >= 0 else COLORS["red"] for v in histogram]

    fig.add_trace(go.Bar(
        x=histogram.index, y=histogram, name="MACD Histogram",
        marker_color=bar_colors, opacity=0.6,
    ), row=4, col=1)

    fig.add_trace(go.Scatter(
        x=macd.index, y=macd, name="MACD",
        line=dict(color=COLORS["blue"], width=1.5),
    ), row=4, col=1)

    fig.add_trace(go.Scatter(
        x=signal.index, y=signal, name="Signal",
        line=dict(color=COLORS["orange"], width=1.5, dash="dot"),
    ), row=4, col=1)

    # Apply layout
    fig.update_layout(
        height=750,
        **LAYOUT_BASE,
        title=dict(
            text=f"<b>{ticker}</b> Technical Analysis Dashboard",
            font=dict(size=16, color=COLORS["text"]),
        ),
    )
    fig.update_xaxes(gridcolor=COLORS["border"])
    fig.update_yaxes(gridcolor=COLORS["border"])

    return fig


def build_confidence_gauge(confidence: float, decision: str) -> go.Figure:
    """Circular gauge for confidence score."""
    color = COLORS[decision]

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=confidence,
        number={"suffix": "%", "font": {"size": 36, "color": color}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": COLORS["subtext"]},
            "bar": {"color": color, "thickness": 0.3},
            "bgcolor": COLORS["surface"],
            "borderwidth": 1,
            "bordercolor": COLORS["border"],
            "steps": [
                {"range": [0, 40], "color": "rgba(248,81,73,0.15)"},
                {"range": [40, 65], "color": "rgba(255,214,10,0.15)"},
                {"range": [65, 100], "color": "rgba(63,185,80,0.15)"},
            ],
            "threshold": {
                "line": {"color": color, "width": 3},
                "thickness": 0.75,
                "value": confidence,
            },
        },
        title={"text": f"<b>{decision}</b><br>Confidence", "font": {"size": 14, "color": color}},
    ))

    fig.update_layout(
        height=250,
        paper_bgcolor=COLORS["background"],
        plot_bgcolor=COLORS["surface"],
        font=dict(color=COLORS["text"], family="monospace"),
        margin=dict(l=20, r=20, t=20, b=10),
    )
    return fig


def build_probability_bar(fused_probs: dict) -> go.Figure:
    """Horizontal probability distribution bar."""
    labels = list(fused_probs.keys())
    values = [v * 100 for v in fused_probs.values()]
    bar_colors = [COLORS[l] for l in labels]

    fig = go.Figure(go.Bar(
        y=labels, x=values,
        orientation="h",
        marker_color=bar_colors,
        text=[f"{v:.1f}%" for v in values],
        textposition="outside",
    ))

    layout = LAYOUT_BASE.copy()

    layout["xaxis"] = dict(
        range=[0, 105],
        title="Probability (%)",
        gridcolor=COLORS["border"]
    )

    layout["yaxis"] = dict(
        gridcolor=COLORS["border"]
    )

    layout["margin"] = dict(
        l=60, r=40, t=40, b=20
    )

    fig.update_layout(
        height=180,
        **layout,
        title=dict(text="Probability Distribution", font=dict(size=13)),
        showlegend=False,
    )
    return fig
