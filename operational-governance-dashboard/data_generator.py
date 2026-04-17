"""
data_generator.py
Generates realistic synthetic operational governance process data
and seeds the SQLite database.
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

PROCESS_CATEGORIES = [
    "Documentation Review",
    "Controls Reporting",
    "Customer Compliance",
    "SLA Monitoring",
    "Data Governance",
    "Risk Assessment",
]

PROCESS_NAMES = {
    "Documentation Review": ["Policy Doc Review", "Contract Audit", "Regulatory Filing Check", "SOP Validation"],
    "Controls Reporting":   ["Monthly Controls Report", "Executive Dashboard Update", "Audit Trail Verification", "Control Effectiveness Review"],
    "Customer Compliance":  ["KYC Verification", "Onboarding Compliance Check", "Customer Data Audit", "Dispute Resolution Review"],
    "SLA Monitoring":       ["Response Time Tracking", "Escalation Compliance", "Resolution Rate Review", "Turnaround Time Audit"],
    "Data Governance":      ["Data Quality Check", "Metadata Validation", "Data Lineage Review", "Access Rights Audit"],
    "Risk Assessment":      ["Operational Risk Review", "Vendor Risk Assessment", "IT Risk Report", "Third-Party Compliance"],
}

SLA_LIMIT_HRS = 24  # SLA target: resolve within 24 hrs


def generate_sample_data(db_path: str, n_records: int = 400):
    """Generate and seed synthetic process metrics into SQLite."""
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE IF EXISTS process_metrics")
    conn.execute("""
        CREATE TABLE process_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            process_name TEXT,
            process_category TEXT,
            resolution_hrs REAL,
            sla_met INTEGER,
            gap_score REAL,
            status TEXT,
            month TEXT,
            recorded_date TEXT,
            assignee TEXT,
            notes TEXT
        )
    """)

    rows = []
    base_date = datetime.now() - timedelta(days=180)
    assignees = ["Priya S", "Rahul M", "Ananya J", "Kiran B", "Deepa N"]

    for i in range(n_records):
        category = random.choice(PROCESS_CATEGORIES)
        name = random.choice(PROCESS_NAMES[category])

        # Simulate realistic resolution time distribution
        # Most processes meet SLA, some don't (reflecting real governance data)
        sla_met_prob = random.uniform(0.72, 0.98)
        resolution_hrs = np.random.lognormal(mean=2.8, sigma=0.7)
        sla_met = 1 if resolution_hrs <= SLA_LIMIT_HRS else 0

        # Gap score: 0 = no gap, 10 = critical gap
        gap_score = round(np.random.beta(a=2, b=5) * 10, 2)

        # Status based on gap and SLA
        if gap_score > 7 or not sla_met:
            status = "Critical"
        elif gap_score > 4:
            status = "At Risk"
        else:
            status = "Compliant"

        record_date = base_date + timedelta(days=random.randint(0, 180))
        month = record_date.strftime("%Y-%m")

        rows.append({
            "process_name": name,
            "process_category": category,
            "resolution_hrs": round(resolution_hrs, 2),
            "sla_met": sla_met,
            "gap_score": gap_score,
            "status": status,
            "month": month,
            "recorded_date": record_date.strftime("%Y-%m-%d"),
            "assignee": random.choice(assignees),
            "notes": f"Auto-generated record #{i+1}",
        })

    df = pd.DataFrame(rows)
    df.to_sql("process_metrics", conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()
    print(f"[data_generator] Seeded {n_records} records into {db_path}")


if __name__ == "__main__":
    generate_sample_data("data/governance.db")
    print("Sample data generated successfully.")
