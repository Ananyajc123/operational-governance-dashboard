"""
kpi_engine.py
Computes KPIs, SLA metrics, and breach detection for the OG Dashboard.
"""

import pandas as pd

SLA_LIMIT_HRS = 24


def compute_kpis(df: pd.DataFrame) -> dict:
    """
    Compute key performance indicators from process metrics dataframe.

    Returns a dictionary of KPI values used by the dashboard.
    """
    if df.empty:
        return {
            "sla_compliance": 0.0,
            "avg_resolution_hrs": 0.0,
            "sla_limit_hrs": SLA_LIMIT_HRS,
            "open_gaps": 0,
            "total_processes": 0,
            "critical_breaches": 0,
        }

    sla_compliance = df["sla_met"].mean() * 100
    avg_resolution_hrs = df["resolution_hrs"].mean()
    open_gaps = int((df["gap_score"] > 4).sum())
    total_processes = len(df)
    critical_breaches = int((df["status"] == "Critical").sum())

    return {
        "sla_compliance": round(sla_compliance, 2),
        "avg_resolution_hrs": round(avg_resolution_hrs, 2),
        "sla_limit_hrs": SLA_LIMIT_HRS,
        "open_gaps": open_gaps,
        "total_processes": total_processes,
        "critical_breaches": critical_breaches,
    }


def detect_breaches(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """
    Identify processes with SLA breaches or high gap scores.

    Returns a dataframe of breach records with severity and reason.
    """
    breach_rows = []

    # SLA breaches
    sla_breaches = df[df["sla_met"] == 0].copy()
    for _, row in sla_breaches.iterrows():
        breach_rows.append({
            "process_name": row["process_name"],
            "process_category": row["process_category"],
            "severity": "Critical" if row["gap_score"] > 6 else "Warning",
            "breach_reason": f"SLA exceeded: {row['resolution_hrs']:.1f} hrs (limit: {SLA_LIMIT_HRS} hrs)",
            "gap_score": row["gap_score"],
            "recorded_date": row["recorded_date"],
        })

    # Gap score breaches (even if SLA met)
    gap_breaches = df[(df["gap_score"] > 7) & (df["sla_met"] == 1)].copy()
    for _, row in gap_breaches.iterrows():
        breach_rows.append({
            "process_name": row["process_name"],
            "process_category": row["process_category"],
            "severity": "Critical",
            "breach_reason": f"High compliance gap score: {row['gap_score']:.1f}/10",
            "gap_score": row["gap_score"],
            "recorded_date": row["recorded_date"],
        })

    if not breach_rows:
        return pd.DataFrame(columns=["process_name", "process_category", "severity", "breach_reason", "gap_score", "recorded_date"])

    result = pd.DataFrame(breach_rows)
    result = result.sort_values(["severity", "gap_score"], ascending=[True, False])
    return result.head(top_n).reset_index(drop=True)


def compute_gap_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate gap analysis by process category.
    Returns avg gap score and % processes with gaps per category.
    """
    grouped = df.groupby("process_category").agg(
        avg_gap_score=("gap_score", "mean"),
        pct_with_gaps=("gap_score", lambda x: (x > 4).mean() * 100),
        total_processes=("process_name", "count"),
    ).reset_index()
    grouped["avg_gap_score"] = grouped["avg_gap_score"].round(2)
    grouped["pct_with_gaps"] = grouped["pct_with_gaps"].round(1)
    return grouped.sort_values("avg_gap_score", ascending=False)


def compute_sla_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly SLA compliance trend."""
    trend = df.groupby("month")["sla_met"].mean().reset_index()
    trend["sla_compliance_pct"] = (trend["sla_met"] * 100).round(2)
    trend = trend.drop(columns=["sla_met"])
    return trend.sort_values("month")
