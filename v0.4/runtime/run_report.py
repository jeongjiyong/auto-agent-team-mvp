"""Run Report v1 — 디폴트 보기 (Gantt + WD 트리). 정적 HTML 생성. D-008."""
from __future__ import annotations
import html
from datetime import datetime


HTML_TPL = """<!doctype html>
<meta charset="utf-8">
<title>Run Report — {mission}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; }}
  h1 {{ margin-bottom: 0.3rem }}
  .meta {{ color: #666; font-size: 0.9em; }}
  .gantt {{ border: 1px solid #ddd; padding: 1rem; margin: 1rem 0; background: #fafafa; }}
  .gantt-row {{ display: flex; align-items: center; margin: 0.3rem 0; }}
  .gantt-label {{ width: 18rem; font-size: 0.85em; }}
  .gantt-bar  {{ height: 18px; background: linear-gradient(90deg, #4a90e2, #357ab8); border-radius: 3px; }}
  .gantt-bar.failed {{ background: linear-gradient(90deg, #e74c3c, #c0392b); }}
  .wd-tree li {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
  .wd-tree .status-final     {{ color: #2c8f4a; }}
  .wd-tree .status-superseded{{ color: #999; text-decoration: line-through; }}
  .wd-tree .status-failed    {{ color: #c0392b; font-weight: bold; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ddd; padding: 4px 8px; font-size: 0.9em; }}
  th {{ background: #f2f2f2; }}
</style>

<h1>Run Report — {mission}</h1>
<div class="meta">Generated at {now} · Adapter: <b>{adapter}</b></div>

<h2>Task Timeline (Gantt)</h2>
<div class="gantt">
{gantt_rows}
</div>

<h2>Work Document Tree</h2>
<ul class="wd-tree">
{wd_tree}
</ul>

<h2>Rules &amp; Evaluator</h2>
<table>
<tr><th>WD</th><th>Status</th><th>Rules applied</th><th>Hash (head)</th></tr>
{eval_rows}
</table>
"""


def render(report_data: dict) -> str:
    """report_data 형식:
       {
         mission: str, adapter: str,
         tasks: [{task_id, role_id, status, started_at, ended_at}],
         wds:   [{doc_id, version, status, hash, rules_applied}],
       }
    """
    gantt = []
    # 매우 간단한 Gantt — 각 task 길이를 동일하게 표시 (시간 단위 PoC)
    n = len(report_data["tasks"]) or 1
    width_per = max(1.0, 80.0 / n)
    for i, t in enumerate(report_data["tasks"]):
        offset = i * width_per
        label = html.escape(f"{t['task_id']} · {t['role_id']}")
        cls = "failed" if t["status"] != "success" else ""
        gantt.append(
            f'<div class="gantt-row"><span class="gantt-label">{label}</span>'
            f'<span class="gantt-bar {cls}" style="margin-left:{offset:.1f}%; width:{width_per:.1f}%"></span></div>'
        )

    wd_tree = []
    for w in report_data["wds"]:
        sclass = f"status-{w['status']}"
        wd_tree.append(
            f'<li class="{sclass}">{html.escape(w["doc_id"])} v{w["version"]} '
            f'[{w["status"]}] — {html.escape(w["hash"][:12])}…</li>'
        )

    eval_rows = []
    for w in report_data["wds"]:
        rules = ", ".join(w.get("rules_applied") or [])
        eval_rows.append(
            f"<tr><td>{html.escape(w['doc_id'])} v{w['version']}</td>"
            f"<td>{w['status']}</td>"
            f"<td>{html.escape(rules)}</td>"
            f"<td>{html.escape(w['hash'][:16])}…</td></tr>"
        )

    return HTML_TPL.format(
        mission=html.escape(report_data.get("mission") or "(no-mission)"),
        adapter=html.escape(report_data.get("adapter") or "?"),
        now=datetime.utcnow().isoformat(timespec="seconds") + "Z",
        gantt_rows="\n".join(gantt),
        wd_tree="\n".join(wd_tree),
        eval_rows="\n".join(eval_rows),
    )


def build_data_from_lineage(lineage_store, mission_id: str | None, adapter_name: str) -> dict:
    """LineageStore에서 Run Report 데이터 추출."""
    tasks = lineage_store.task_runs(mission_id)
    wds = lineage_store.wds(mission_id)
    return {
        "mission": mission_id or "default",
        "adapter": adapter_name,
        "tasks": [
            {"task_id": t["task_id"], "role_id": "(see agent_instance)",
             "status": t["status"], "started_at": t["started_at"], "ended_at": t["ended_at"]}
            for t in tasks
        ],
        "wds": [
            {"doc_id": w["doc_id"], "version": w["version"], "status": w["status"],
             "hash": w["hash"],
             "rules_applied": __import__("json").loads(w["rules_applied_json"] or "[]")}
            for w in wds
        ],
    }
