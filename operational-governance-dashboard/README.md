# Operational KPI & Governance Dashboard

A full-stack **Operational Governance Dashboard** built for monitoring KPIs, SLA compliance, gap analysis, and automated executive reporting — with an integrated **Agentic AI** layer for intelligent anomaly detection and natural-language report generation.

> Built as a portfolio project demonstrating skills relevant to **Moody's Operational Governance** team.

---

## Features

| Feature | Details |
|---|---|
| **KPI Monitoring** | Real-time SLA compliance rate, avg resolution time, open gaps, critical breaches |
| **SLA Trend Analysis** | Month-over-month compliance trend with target threshold line |
| **Gap Analysis** | Bar chart of compliance gap scores by process category |
| **Performance Heatmap** | SLA performance across categories and months |
| **Breach Detection** | Auto-detects SLA misses and high gap-score processes with severity tagging |
| **Agentic AI Summary** | AI agent generates executive summaries and corrective action recommendations |
| **Document Gap Analysis** | AI scans uploaded documents for compliance gaps vs SLA benchmarks (OpenAI function-calling) |
| **CSV Export** | One-click export of full process metrics report with summary stats |
| **Auto Refresh** | Dashboard refreshes every 30 seconds |

---

## Tech Stack

- **Python** — core language
- **Plotly Dash** — interactive dashboard framework
- **Pandas / NumPy** — data processing and KPI computation
- **SQLite** — persistent process metrics storage
- **OpenAI API (GPT-4o-mini)** — Agentic AI executive summaries and document gap analysis via function-calling
- **Plotly** — data visualization (line charts, bar charts, heatmaps, pie charts)

---

## Project Structure

```
operational-governance-dashboard/
├── app.py                  # Main Dash application & callbacks
├── data_generator.py       # Synthetic governance data seeding
├── kpi_engine.py           # KPI computation & breach detection logic
├── ai_agent.py             # Agentic AI: executive summary + doc gap analysis
├── report_exporter.py      # CSV report export with summary stats
├── requirements.txt
├── data/                   # SQLite database (auto-created)
└── reports/                # Exported CSV reports (auto-created)
```

---

## Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/Ananyajc123/operational-governance-dashboard.git
cd operational-governance-dashboard

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) Set OpenAI API key for AI summaries
export OPENAI_API_KEY=your_key_here

# 4. Run the dashboard
python app.py
```

Open `http://localhost:8050` in your browser.

> **No API key needed** — the dashboard works fully with a rule-based AI fallback if no OpenAI key is set.

---

## KPI Definitions

| KPI | Definition | Target |
|---|---|---|
| SLA Compliance Rate | % of processes resolved within SLA time limit | ≥ 95% |
| Avg Resolution Time | Mean hours to resolve a process | ≤ 24 hrs |
| Gap Score | 0–10 score measuring compliance gap severity | < 4 |
| Open Gaps | Count of processes with gap score > 4 | Minimize |
| Critical Breaches | SLA miss + high gap score | 0 |

---

## Agentic AI Architecture

```
User clicks "Generate Summary"
        ↓
KPI Engine computes metrics & detects breaches
        ↓
AI Agent (ai_agent.py) receives structured KPI dict + breach list
        ↓
  [OpenAI available?]
    YES → GPT-4o-mini generates executive summary with recommended actions
    NO  → Rule-based engine generates structured summary
        ↓
Dashboard renders summary as formatted report
```

For document analysis, the agent uses **OpenAI function-calling** to return structured JSON gap findings instead of free-form text — ensuring machine-readable output suitable for automation pipelines.

---

## Screenshots

> Dashboard features KPI cards, SLA trend, gap analysis, performance heatmap, AI executive summary, breach alerts, and data table with CSV export.

---

## License

MIT
