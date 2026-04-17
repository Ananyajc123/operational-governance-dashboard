"""
ai_agent.py
Agentic AI layer: uses OpenAI function-calling to generate executive
summaries, detect KPI anomalies, and analyze document compliance gaps.

If no OPENAI_API_KEY is set, falls back to a rule-based summary engine
so the dashboard is fully functional without an API key.
"""

import os
import json
import pandas as pd

# ── Optional OpenAI import ─────────────────────────────────────────────────
try:
    from openai import OpenAI
    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False


def _rule_based_summary(kpis: dict, breaches: pd.DataFrame) -> str:
    """
    Fallback: generate a structured executive summary using business rules.
    Used when OpenAI API is unavailable.
    """
    lines = []
    lines.append("📊 OPERATIONAL GOVERNANCE — EXECUTIVE SUMMARY")
    lines.append(f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")

    # SLA Status
    sla = kpis["sla_compliance"]
    if sla >= 95:
        lines.append(f"✅ SLA Compliance: {sla:.1f}% — On Track (Target ≥95%)")
    elif sla >= 85:
        lines.append(f"⚠️  SLA Compliance: {sla:.1f}% — Below Target. Corrective action recommended.")
    else:
        lines.append(f"🔴 SLA Compliance: {sla:.1f}% — Critical. Immediate escalation required.")

    # Resolution Time
    avg_hrs = kpis["avg_resolution_hrs"]
    limit = kpis["sla_limit_hrs"]
    if avg_hrs <= limit:
        lines.append(f"✅ Avg Resolution Time: {avg_hrs:.1f} hrs — Within SLA limit ({limit} hrs)")
    else:
        lines.append(f"🔴 Avg Resolution Time: {avg_hrs:.1f} hrs — Exceeds SLA limit ({limit} hrs)")

    # Gaps
    gaps = kpis["open_gaps"]
    lines.append(f"📋 Open Compliance Gaps: {gaps} processes require review")

    # Critical Breaches
    cb = kpis["critical_breaches"]
    if cb == 0:
        lines.append("✅ No critical breaches detected in current period.")
    else:
        lines.append(f"🔴 {cb} Critical Breach(es) detected — see Breach Alerts panel.")

    lines.append("")
    lines.append("RECOMMENDED ACTIONS:")

    if sla < 95:
        lines.append("• Review and prioritize processes with SLA misses; assign dedicated owners.")
    if gaps > 10:
        lines.append("• Conduct gap remediation sprint targeting top 5 categories by gap score.")
    if cb > 0:
        lines.append("• Escalate critical breaches to process owners within 24 hours.")
    if sla >= 95 and cb == 0:
        lines.append("• Maintain current performance. Schedule quarterly documentation review.")

    lines.append("")
    lines.append(f"Total Processes Monitored: {kpis['total_processes']}")

    return "\n".join(lines)


def generate_executive_summary(kpis: dict, breaches: pd.DataFrame) -> str:
    """
    Generate an AI executive summary.
    Uses OpenAI GPT-4 if API key available, else rule-based fallback.
    """
    api_key = os.getenv("OPENAI_API_KEY")

    if not _OPENAI_AVAILABLE or not api_key:
        return _rule_based_summary(kpis, breaches)

    client = OpenAI(api_key=api_key)

    breach_summary = breaches[["process_name", "severity", "breach_reason"]].to_dict("records") if not breaches.empty else []

    prompt = f"""
You are an Operational Governance analyst at a financial services firm.
Produce a concise executive summary (5-8 bullet points) for senior management based on the following KPI data.
Use clear, professional language. Flag risks and suggest specific corrective actions.

KPIs:
- SLA Compliance: {kpis['sla_compliance']}% (target ≥95%)
- Avg Resolution Time: {kpis['avg_resolution_hrs']} hrs (SLA limit: {kpis['sla_limit_hrs']} hrs)
- Open Compliance Gaps: {kpis['open_gaps']}
- Critical Breaches: {kpis['critical_breaches']}
- Total Processes: {kpis['total_processes']}

Top Breaches:
{json.dumps(breach_summary[:5], indent=2)}

Format as plain text with emoji bullets. End with a 'Recommended Actions' section.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        return _rule_based_summary(kpis, breaches) + f"\n\n[Note: AI generation failed: {e}]"


def analyze_document_gaps(document_text: str, sla_benchmarks: dict) -> dict:
    """
    Agentic AI: analyze an uploaded document for compliance gaps
    against SLA benchmarks.

    Returns structured findings dict.
    """
    api_key = os.getenv("OPENAI_API_KEY")

    if not _OPENAI_AVAILABLE or not api_key:
        # Rule-based fallback: simple keyword scan
        findings = []
        keywords_required = ["SLA", "resolution time", "escalation", "audit", "compliance", "review"]
        missing = [kw for kw in keywords_required if kw.lower() not in document_text.lower()]
        if missing:
            findings.append({
                "gap": "Missing required governance terms",
                "details": f"Document does not mention: {', '.join(missing)}",
                "severity": "Warning",
            })
        return {"findings": findings, "gap_count": len(findings), "method": "rule-based"}

    client = OpenAI(api_key=api_key)

    # Define gap-detection tool for function calling
    tools = [
        {
            "type": "function",
            "function": {
                "name": "report_compliance_gaps",
                "description": "Report compliance gaps found in the document",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "gaps": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "gap": {"type": "string"},
                                    "details": {"type": "string"},
                                    "severity": {"type": "string", "enum": ["Critical", "Warning", "Info"]},
                                },
                            },
                        }
                    },
                    "required": ["gaps"],
                },
            },
        }
    ]

    prompt = f"""
Analyze this governance document for compliance gaps against these SLA benchmarks:
{json.dumps(sla_benchmarks, indent=2)}

Document excerpt:
{document_text[:2000]}

Use the report_compliance_gaps function to return structured findings.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            tools=tools,
            tool_choice={"type": "function", "function": {"name": "report_compliance_gaps"}},
            max_tokens=800,
        )
        tool_call = response.choices[0].message.tool_calls[0]
        result = json.loads(tool_call.function.arguments)
        result["method"] = "openai-function-calling"
        result["gap_count"] = len(result.get("gaps", []))
        return result
    except Exception as e:
        return {"findings": [], "gap_count": 0, "error": str(e), "method": "failed"}
