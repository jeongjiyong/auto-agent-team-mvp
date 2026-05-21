"""Run Report v2 (v0.7) - Gantt + WD tree + cost card + subscription display."""
from __future__ import annotations
import html
import json
from datetime import datetime


HTML_TPL = """<!doctype html>
<meta charset="utf-8">
<title>Run Report - {mission}</title>
<style>
  body {{ font-family: -apple-system, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; }}
  .meta {{ color: #666; font-size: 0.9em; }}
  .cost-card {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 1rem 0;
                padding: 1rem; background: #f5f7fa; border: 1px solid #d6dae0; border-radius: 6px; }}
  .cost-card .item {{ text-align: center; }}
  .cost-card .label {{ font-size: 0.75em; color: #555; text-transform: uppercase; }}
  .cost-card .value {{ font-size: 1.4em; font-weight: 600; color: #2c3e50; margin-top: 0.2rem; }}
  .cost-card .cap {{ font-size: 0.75em; color: #999; }}
  .cost-card .warn {{ color: #c0392b; }}
  .gantt {{ border: 1px solid #ddd; padding: 1rem; margin: 1rem 0; background: #fafafa; }}
  .gantt-row {{ display: flex; align-items: center; margin: 0.3rem 0; }}
  .gantt-label {{ width: 18rem; font-size: 0.85em; }}
  .gantt-bar {{ height: 18px; background: linear-gradient(90deg, #4a90e2, #357ab8); border-radius: 3px; }}
  .gantt-bar.failed {{ background: linear-gradient(90deg, #e74c3c, #c0392b); }}
  .wd-tree li {{ font-family: ui-monospace, Menlo, monospace; }}
  .wd-tree .status-final {{ color: #2c8f4a; }}
  .wd-tree .status-superseded {{ color: #999; text-decoration: line-through; }}
  .wd-tree .status-failed {{ color: #c0392b; font-weight: bold; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ddd; padding: 4px 8px; font-size: 0.9em; }}
  th {{ background: #f2f2f2; }}
</style>

<h1>Run Report - {mission}</h1>
<div class="meta">Generated {now} - Adapter: <b>{adapter}</b> - Provider: <b>{provider}</b> - Billing: <b>{billing_label}</b></div>

<div class="cost-card">
  <div class="item"><div class="label">Tokens</div><div class="value{tokens_class}">{tokens}</div><div class="cap">cap {tokens_cap} - {tokens_pct}%</div></div>
  <div class="item"><div class="label">{billing_card_label}</div><div class="value{cost_class}">{billing_card_value}</div><div class="cap">{billing_card_cap}</div></div>
  <div class="item"><div class="label">Elapsed</div><div class="value">{elapsed_min}m</div><div class="cap">cap {minutes_cap}m</div></div>
  <div class="item"><div class="label">LLM Calls</div><div class="value">{calls}</div><div class="cap">{calls_cap_label}</div></div>
</div>

<h2>Task Timeline</h2>
<div class="gantt">{gantt_rows}</div>

<h2>Work Document Tree</h2>
<ul class="wd-tree">{wd_tree}</ul>

<h2>Rules</h2>
<table><tr><th>WD</th><th>Status</th><th>Rules</th><th>Hash</th></tr>{eval_rows}</table>
"""


def render(report_data):
    n = len(report_data["tasks"]) or 1
    width_per = max(1.0, 80.0 / n)
    gantt = []
    for i, t in enumerate(report_data["tasks"]):
        offset = i * width_per
        cls = "failed" if t["status"] != "success" else ""
        label = html.escape(f"{t['task_id']} - {t['role_id']}")
        gantt.append(f'<div class="gantt-row"><span class="gantt-label">{label}</span><span class="gantt-bar {cls}" style="margin-left:{offset:.1f}%; width:{width_per:.1f}%"></span></div>')

    wd_tree = []
    for w in report_data["wds"]:
        wd_tree.append(f'<li class="status-{w["status"]}">{html.escape(w["doc_id"])} v{w["version"]} [{w["status"]}] - {html.escape(w["hash"][:12])}</li>')

    eval_rows = []
    for w in report_data["wds"]:
        rules = ", ".join(w.get("rules_applied") or [])
        eval_rows.append(f"<tr><td>{html.escape(w['doc_id'])} v{w['version']}</td><td>{w['status']}</td><td>{html.escape(rules)}</td><td>{html.escape(w['hash'][:16])}</td></tr>")

    b = report_data.get("budget") or {}
    billing_mode = b.get("billing_mode", "api_key")
    billing_label = b.get("billing_label", "PAYG")
    tokens = b.get("tokens", 0)
    tokens_cap = b.get("tokens_cap", 1) or 1
    tokens_pct = b.get("tokens_pct", 0)
    cost_usd = b.get("cost_usd", 0.0)
    cost_cap = b.get("cost_usd_cap", 0.0)
    cost_pct = b.get("cost_pct", 0)
    elapsed_min = b.get("elapsed_minutes", 0)
    minutes_cap = b.get("minutes_cap", 0)
    calls = b.get("calls", 0)
    calls_cap = b.get("calls_cap", 0)
    calls_pct = b.get("calls_pct", 0)

    if billing_mode == "subscription":
        billing_card_label = "Requests (subscription)"
        billing_card_value = f"{calls}"
        billing_card_cap = f"cap {calls_cap} - {calls_pct}%"
        cost_cls = " warn" if calls_pct >= 80 else ""
        calls_cap_label = "subscription"
    else:
        billing_card_label = "Cost (USD)"
        billing_card_value = f"${cost_usd:.4f}"
        billing_card_cap = f"cap ${cost_cap:.2f} - {cost_pct}%"
        cost_cls = " warn" if cost_pct >= 80 else ""
        calls_cap_label = f"cap ${cost_cap:.2f}"

    return HTML_TPL.format(
        mission=html.escape(report_data.get("mission") or "(no-mission)"),
        adapter=html.escape(report_data.get("adapter") or "?"),
        provider=html.escape(report_data.get("provider") or "?"),
        billing_label=html.escape(billing_label),
        now=datetime.utcnow().isoformat(timespec="seconds") + "Z",
        gantt_rows="\n".join(gantt),
        wd_tree="\n".join(wd_tree),
        eval_rows="\n".join(eval_rows),
        tokens=tokens, tokens_cap=tokens_cap, tokens_pct=tokens_pct,
        tokens_class=" warn" if tokens_pct >= 80 else "",
        billing_card_label=billing_card_label,
        billing_card_value=billing_card_value,
        billing_card_cap=billing_card_cap,
        cost_class=cost_cls,
        elapsed_min=f"{elapsed_min:.1f}",
        minutes_cap=minutes_cap,
        calls=calls,
        calls_cap_label=calls_cap_label,
    )


def build_data_from_lineage(lineage_store, mission_id, adapter_name, *, budget=None, provider_name="mock", cache_stats=None):
    tasks = lineage_store.task_runs(mission_id)
    wds = lineage_store.wds(mission_id)
    if budget:
        budget_status = budget.status()
    else:
        budget_status = {
            "tokens": 0, "tokens_cap": 0, "tokens_pct": 0,
            "cost_usd": 0.0, "cost_usd_cap": 0.0, "cost_pct": 0,
            "elapsed_minutes": 0, "minutes_cap": 0, "calls": 0,
            "calls_cap": 0, "calls_pct": 0,
            "billing_mode": "api_key", "billing_label": "PAYG",
        }
    return {
        "mission": mission_id or "default",
        "adapter": adapter_name,
        "provider": provider_name,
        "budget": budget_status,
        "tasks": [
            {"task_id": t["task_id"], "role_id": "(see agent_instance)",
             "status": t["status"], "started_at": t["started_at"], "ended_at": t["ended_at"]}
            for t in tasks
        ],
        "wds": [
            {"doc_id": w["doc_id"], "version": w["version"], "status": w["status"],
             "hash": w["hash"],
             "rules_applied": json.loads(w["rules_applied_json"] or "[]")}
            for w in wds
        ],
    }
