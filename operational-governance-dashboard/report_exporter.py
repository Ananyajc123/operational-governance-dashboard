"""
report_exporter.py
Exports operational governance reports to CSV and generates
summary statistics for executive reporting.
"""

import pandas as pd
import os
from datetime import datetime


def export_csv_report(df: pd.DataFrame, output_dir: str = "reports") -> str:
    """
    Export full process metrics as a CSV report with summary stats appended.
    Returns the path to the generated file.
    """
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(output_dir, f"og_report_{timestamp}.csv")

    # Main data
    export_df = df.copy()
    export_df["sla_status"] = export_df["sla_met"].map({1: "Met", 0: "Missed"})

    # Summary section
    summary = pd.DataFrame([
        {"Metric": "Total Processes", "Value": len(df)},
        {"Metric": "SLA Compliance %", "Value": f"{df['sla_met'].mean() * 100:.1f}%"},
        {"Metric": "Avg Resolution Time (hrs)", "Value": f"{df['resolution_hrs'].mean():.1f}"},
        {"Metric": "Open Gaps (score > 4)", "Value": int((df["gap_score"] > 4).sum())},
        {"Metric": "Critical Processes", "Value": int((df["status"] == "Critical").sum())},
        {"Metric": "Report Generated", "Value": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
    ])

    with open(path, "w") as f:
        f.write("# OPERATIONAL GOVERNANCE REPORT\n")
        f.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("## SUMMARY\n")
        summary.to_csv(f, index=False)
        f.write("\n## PROCESS DETAIL\n")
        export_df.to_csv(f, index=False)

    print(f"[report_exporter] Report saved to {path}")
    return path


def export_gap_analysis_report(df: pd.DataFrame, output_dir: str = "reports") -> str:
    """Export a gap analysis report grouped by process category."""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(output_dir, f"gap_analysis_{timestamp}.csv")

    gap_df = df.groupby("process_category").agg(
        avg_gap_score=("gap_score", "mean"),
        max_gap_score=("gap_score", "max"),
        processes_with_gaps=("gap_score", lambda x: (x > 4).sum()),
        total_processes=("process_name", "count"),
        sla_compliance_pct=("sla_met", lambda x: x.mean() * 100),
    ).reset_index()

    gap_df["avg_gap_score"] = gap_df["avg_gap_score"].round(2)
    gap_df["sla_compliance_pct"] = gap_df["sla_compliance_pct"].round(1)
    gap_df = gap_df.sort_values("avg_gap_score", ascending=False)

    gap_df.to_csv(path, index=False)
    print(f"[report_exporter] Gap analysis saved to {path}")
    return path
