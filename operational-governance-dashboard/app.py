"""
Operational KPI & Governance Dashboard
Moody's-style OG Dashboard with Agentic AI reporting
Author: Ananya J C
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import sqlite3
from datetime import datetime
import os

from data_generator import generate_sample_data
from kpi_engine import compute_kpis, detect_breaches
from ai_agent import generate_executive_summary, analyze_document_gaps
from report_exporter import export_csv_report

# ── Initialize DB & seed data ──────────────────────────────────────────────
DB_PATH = "data/governance.db"
os.makedirs("data", exist_ok=True)
os.makedirs("reports", exist_ok=True)
generate_sample_data(DB_PATH)

# ── Dash App ───────────────────────────────────────────────────────────────
app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "OG KPI Dashboard"

# Color palette
COLORS = {
    "bg": "#0f1117",
    "card": "#1a1d27",
    "accent": "#3b82f6",
    "green": "#22c55e",
    "red": "#ef4444",
    "yellow": "#f59e0b",
    "text": "#e2e8f0",
    "subtext": "#94a3b8",
}

CARD_STYLE = {
    "backgroundColor": COLORS["card"],
    "borderRadius": "12px",
    "padding": "20px",
    "marginBottom": "16px",
    "border": f"1px solid #2d3148",
}


def kpi_card(title, value, delta, color):
    return html.Div([
        html.P(title, style={"color": COLORS["subtext"], "fontSize": "12px", "marginBottom": "4px", "margin": "0 0 4px 0"}),
        html.H2(value, style={"color": color, "margin": "0", "fontSize": "28px"}),
        html.P(delta, style={"color": COLORS["subtext"], "fontSize": "11px", "margin": "4px 0 0 0"}),
    ], style={**CARD_STYLE, "minWidth": "160px", "flex": "1"})


app.layout = html.Div(style={"backgroundColor": COLORS["bg"], "minHeight": "100vh", "fontFamily": "Inter, sans-serif", "color": COLORS["text"], "padding": "24px"}, children=[

    # Header
    html.Div([
        html.H1("Operational Governance Dashboard", style={"margin": "0", "fontSize": "22px"}),
        html.P("Moody's Commercial OG · KPI & SLA Monitoring", style={"color": COLORS["subtext"], "margin": "4px 0 0 0", "fontSize": "13px"}),
    ], style={"marginBottom": "24px"}),

    # Refresh interval
    dcc.Interval(id="interval", interval=30000, n_intervals=0),

    # KPI Cards Row
    html.Div(id="kpi-cards", style={"display": "flex", "gap": "16px", "marginBottom": "24px", "flexWrap": "wrap"}),

    # Charts Row
    html.Div([
        html.Div([dcc.Graph(id="sla-trend", style={"height": "280px"})], style={**CARD_STYLE, "flex": "2"}),
        html.Div([dcc.Graph(id="breach-pie", style={"height": "280px"})], style={**CARD_STYLE, "flex": "1"}),
    ], style={"display": "flex", "gap": "16px", "marginBottom": "16px"}),

    # Gap Analysis + Performance
    html.Div([
        html.Div([dcc.Graph(id="gap-bar", style={"height": "260px"})], style={**CARD_STYLE, "flex": "1"}),
        html.Div([dcc.Graph(id="perf-heatmap", style={"height": "260px"})], style={**CARD_STYLE, "flex": "1"}),
    ], style={"display": "flex", "gap": "16px", "marginBottom": "16px"}),

    # AI Executive Summary
    html.Div([
        html.Div([
            html.H3("AI Executive Summary", style={"margin": "0 0 12px 0", "fontSize": "15px"}),
            html.Button("Generate Summary", id="gen-btn", n_clicks=0,
                        style={"backgroundColor": COLORS["accent"], "color": "white", "border": "none",
                               "borderRadius": "8px", "padding": "8px 16px", "cursor": "pointer", "marginBottom": "12px"}),
            dcc.Loading(html.Div(id="ai-summary", style={"fontSize": "13px", "lineHeight": "1.7", "color": COLORS["text"]})),
        ], style={**CARD_STYLE, "flex": "1"}),

        html.Div([
            html.H3("Breach Alerts", style={"margin": "0 0 12px 0", "fontSize": "15px"}),
            html.Div(id="breach-alerts"),
        ], style={**CARD_STYLE, "flex": "1"}),
    ], style={"display": "flex", "gap": "16px", "marginBottom": "16px"}),

    # Data Table + Export
    html.Div([
        html.Div([
            html.H3("Process Metrics Detail", style={"margin": "0 0 12px 0", "fontSize": "15px"}),
            html.Button("Export CSV Report", id="export-btn", n_clicks=0,
                        style={"backgroundColor": "#22c55e", "color": "white", "border": "none",
                               "borderRadius": "8px", "padding": "6px 14px", "cursor": "pointer", "marginBottom": "12px", "fontSize": "12px"}),
            html.Div(id="export-status", style={"fontSize": "12px", "color": COLORS["green"], "marginBottom": "8px"}),
            html.Div(id="data-table"),
        ], style=CARD_STYLE),
    ]),

    dcc.Download(id="download"),
])


# ── Callbacks ──────────────────────────────────────────────────────────────

@app.callback(
    Output("kpi-cards", "children"),
    Output("sla-trend", "figure"),
    Output("breach-pie", "figure"),
    Output("gap-bar", "figure"),
    Output("perf-heatmap", "figure"),
    Output("breach-alerts", "children"),
    Output("data-table", "children"),
    Input("interval", "n_intervals"),
)
def update_dashboard(_):
    conn = sqlite3.connect(DB_PATH)
    metrics_df = pd.read_sql("SELECT * FROM process_metrics ORDER BY recorded_date DESC LIMIT 200", conn)
    conn.close()

    kpis = compute_kpis(metrics_df)
    breaches = detect_breaches(metrics_df)

    # KPI Cards
    cards = [
        kpi_card("SLA Compliance Rate", f"{kpis['sla_compliance']:.1f}%",
                 f"Target: ≥95% | {'✓ On Track' if kpis['sla_compliance'] >= 95 else '⚠ Below Target'}",
                 COLORS["green"] if kpis["sla_compliance"] >= 95 else COLORS["red"]),
        kpi_card("Avg Resolution Time", f"{kpis['avg_resolution_hrs']:.1f} hrs",
                 f"SLA Limit: {kpis['sla_limit_hrs']} hrs",
                 COLORS["green"] if kpis["avg_resolution_hrs"] <= kpis["sla_limit_hrs"] else COLORS["red"]),
        kpi_card("Open Gaps", str(kpis["open_gaps"]),
                 "Processes with compliance gaps",
                 COLORS["yellow"] if kpis["open_gaps"] > 0 else COLORS["green"]),
        kpi_card("Total Processes", str(kpis["total_processes"]),
                 f"Monitored this period",
                 COLORS["accent"]),
        kpi_card("Critical Breaches", str(kpis["critical_breaches"]),
                 "Require immediate action",
                 COLORS["red"] if kpis["critical_breaches"] > 0 else COLORS["green"]),
    ]

    # SLA Trend Line
    trend = metrics_df.groupby("recorded_date")["sla_met"].mean().reset_index()
    trend["sla_met"] = trend["sla_met"] * 100
    sla_fig = go.Figure()
    sla_fig.add_trace(go.Scatter(x=trend["recorded_date"], y=trend["sla_met"],
                                  mode="lines+markers", name="SLA Compliance %",
                                  line=dict(color=COLORS["accent"], width=2)))
    sla_fig.add_hline(y=95, line_dash="dot", line_color=COLORS["red"], annotation_text="Target 95%")
    sla_fig.update_layout(title="SLA Compliance Trend", paper_bgcolor="rgba(0,0,0,0)",
                           plot_bgcolor="rgba(0,0,0,0)", font_color=COLORS["text"],
                           margin=dict(l=40, r=20, t=40, b=40),
                           xaxis=dict(gridcolor="#2d3148"), yaxis=dict(gridcolor="#2d3148", range=[0, 110]))

    # Breach Pie
    status_counts = metrics_df["status"].value_counts()
    pie_fig = go.Figure(go.Pie(labels=status_counts.index, values=status_counts.values,
                                hole=0.4, marker_colors=[COLORS["green"], COLORS["yellow"], COLORS["red"]]))
    pie_fig.update_layout(title="Process Status Distribution", paper_bgcolor="rgba(0,0,0,0)",
                           font_color=COLORS["text"], margin=dict(l=20, r=20, t=40, b=20))

    # Gap Analysis Bar
    gap_df = metrics_df.groupby("process_category")["gap_score"].mean().reset_index().sort_values("gap_score", ascending=True)
    gap_fig = px.bar(gap_df, x="gap_score", y="process_category", orientation="h",
                      title="Gap Analysis by Process Category",
                      color="gap_score", color_continuous_scale=["#22c55e", "#f59e0b", "#ef4444"])
    gap_fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                           font_color=COLORS["text"], margin=dict(l=20, r=20, t=40, b=40),
                           xaxis=dict(gridcolor="#2d3148"), yaxis=dict(gridcolor="#2d3148"),
                           coloraxis_showscale=False)

    # Performance Heatmap
    pivot = metrics_df.pivot_table(index="process_category", columns="month", values="sla_met", aggfunc="mean") * 100
    heatmap_fig = go.Figure(go.Heatmap(z=pivot.values, x=pivot.columns, y=pivot.index,
                                        colorscale="RdYlGn", zmin=0, zmax=100))
    heatmap_fig.update_layout(title="SLA Performance Heatmap (by Category & Month)",
                               paper_bgcolor="rgba(0,0,0,0)", font_color=COLORS["text"],
                               margin=dict(l=20, r=20, t=40, b=40))

    # Breach Alerts
    alert_items = []
    for _, row in breaches.iterrows():
        alert_items.append(html.Div([
            html.Span("🔴 " if row["severity"] == "Critical" else "🟡 ",
                       style={"fontSize": "14px"}),
            html.Span(f"{row['process_name']}: {row['breach_reason']}",
                       style={"fontSize": "12px", "color": COLORS["red"] if row["severity"] == "Critical" else COLORS["yellow"]}),
        ], style={"marginBottom": "8px"}))
    if not alert_items:
        alert_items = [html.P("✅ No active breaches", style={"color": COLORS["green"], "fontSize": "13px"})]

    # Data Table
    display_cols = ["process_name", "process_category", "sla_met", "resolution_hrs", "gap_score", "status", "recorded_date"]
    table_df = metrics_df[display_cols].head(20).copy()
    table_df["sla_met"] = table_df["sla_met"].map({1: "✓ Met", 0: "✗ Missed"})
    table = dash_table.DataTable(
        data=table_df.to_dict("records"),
        columns=[{"name": c.replace("_", " ").title(), "id": c} for c in display_cols],
        style_table={"overflowX": "auto"},
        style_header={"backgroundColor": "#2d3148", "color": COLORS["text"], "fontWeight": "bold", "fontSize": "12px"},
        style_cell={"backgroundColor": COLORS["card"], "color": COLORS["text"], "fontSize": "11px",
                     "border": "1px solid #2d3148", "padding": "6px"},
        style_data_conditional=[
            {"if": {"filter_query": '{sla_met} = "✗ Missed"'}, "color": COLORS["red"]},
            {"if": {"filter_query": '{status} = "Critical"'}, "backgroundColor": "#2a1a1a"},
        ],
        page_size=10,
    )

    return cards, sla_fig, pie_fig, gap_fig, heatmap_fig, alert_items, table


@app.callback(
    Output("ai-summary", "children"),
    Input("gen-btn", "n_clicks"),
    prevent_initial_call=True,
)
def generate_summary(n):
    conn = sqlite3.connect(DB_PATH)
    metrics_df = pd.read_sql("SELECT * FROM process_metrics ORDER BY recorded_date DESC LIMIT 200", conn)
    conn.close()
    kpis = compute_kpis(metrics_df)
    breaches = detect_breaches(metrics_df)
    summary = generate_executive_summary(kpis, breaches)
    return [html.P(line, style={"margin": "0 0 8px 0"}) for line in summary.split("\n") if line.strip()]


@app.callback(
    Output("download", "data"),
    Output("export-status", "children"),
    Input("export-btn", "n_clicks"),
    prevent_initial_call=True,
)
def export_report(n):
    conn = sqlite3.connect(DB_PATH)
    metrics_df = pd.read_sql("SELECT * FROM process_metrics", conn)
    conn.close()
    path = export_csv_report(metrics_df)
    return dcc.send_file(path), f"✓ Report exported: {os.path.basename(path)}"


if __name__ == "__main__":
    app.run(debug=True)
