"""Plotly uses the same muted colors and currency labels on every page."""

from decimal import Decimal

import plotly.graph_objects as go
import streamlit as st

from modules.formatting import rupees

COLORS = [
    "#344767",
    "#508478",
    "#B68A51",
    "#8294AC",
    "#785B73",
    "#48647A",
    "#916352",
    "#707A60",
]


def chart(title, rows, label, value, kind="bar", currency=True, group=None):
    with st.card(title, key="chart_" + value + "_" + label):
        if not rows or not any(r[value] for r in rows):
            st.caption("No activity in this selection.")
            return
        fig = go.Figure()
        groups = list(dict.fromkeys(row[group] for row in rows)) if group else [None]
        for idx, name in enumerate(groups):
            subset = [r for r in rows if not group or r[group] == name]
            labels = [str(r[label]) for r in subset]
            values = [r[value] for r in subset]
            display = [rupees(v) if currency else str(v) for v in values]
            color = COLORS[idx % len(COLORS)]
            if kind == "ring":
                fig.add_pie(
                    labels=labels,
                    values=values,
                    hole=0.49,
                    sort=False,
                    marker={"colors": COLORS, "line": {"color": "white", "width": 3}},
                    textinfo="percent",
                    texttemplate="%{percent:.0%}",
                    insidetextfont={"size": 13},
                    textposition="inside",
                    insidetextorientation="horizontal",
                    customdata=display,
                    hovertemplate="%{label} · %{customdata}<extra></extra>",
                )
            elif kind == "line":
                fig.add_scatter(
                    x=labels,
                    y=values,
                    mode="lines+markers",
                    name=name or title,
                    line={"color": color, "width": 2 if group else 3},
                    marker={"size": 7},
                    customdata=display,
                    hovertemplate="%{x} · %{customdata}<extra>%{fullData.name}</extra>",
                )
            else:
                fig.add_bar(
                    y=labels,
                    x=values,
                    orientation="h",
                    marker_color=color,
                    customdata=display,
                    hovertemplate="%{y} · %{customdata}<extra></extra>",
                )
        fig.update_layout(
            template="plotly_white",
            height=276 if group else 230,
            margin={"l": 5, "r": 12, "t": 10, "b": 4},
            bargap=0.42,
            font={"family": "Segoe UI, sans-serif", "size": 12, "color": "#505565"},
            showlegend=kind == "ring" or bool(group),
            legend={
                "orientation": "h",
                "x": 0.5,
                "xanchor": "center",
                "y": -0.08,
                "yanchor": "top",
            },
        )
        if kind != "ring":
            category = "xaxis" if kind == "line" else "yaxis"
            numeric = "yaxis" if kind == "line" else "xaxis"
            fig.update_layout(
                {
                    category: {
                        "type": "category",
                        "automargin": True,
                        "showgrid": False,
                        "autorange": True if kind == "line" else "reversed",
                        "nticks": 6 if kind == "line" else 10,
                    },
                    numeric: {
                        "tickprefix": "₹" if currency else "",
                        "gridcolor": "#EDF0F4",
                        "rangemode": "tozero",
                        "nticks": 5,
                        "automargin": True,
                    },
                }
            )
            if currency:
                peak = max(r[value] for r in rows)
                unit, suffix = (
                    (10000000, "Cr")
                    if peak >= 10000000
                    else (100000, "L")
                    if peak >= 100000
                    else (1000, "k")
                    if peak >= 1000
                    else (1, "")
                )
                ticks = [Decimal(peak) * i / 4 for i in range(5)]
                tick_labels = [
                    "₹" + f"{v / unit:.2f}".rstrip("0").rstrip(".") + suffix
                    if v
                    else "₹0"
                    for v in ticks
                ]
                fig.update_layout(
                    {numeric: {"tickvals": ticks, "ticktext": tick_labels}}
                )
        st.plotly_chart(
            fig,
            theme=None,
            config={"displayModeBar": False, "scrollZoom": False},
            alt=f"{title} by {label.replace('_', ' ')} for the selected sales",
        )
