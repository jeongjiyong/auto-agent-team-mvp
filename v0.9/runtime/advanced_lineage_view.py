"""Advanced Lineage Graph 시각화 (D-008 고급 보기).

vis-network JSON을 HTML 안에 임베드. 정적 파일.
"""
from __future__ import annotations
import html
import json


HTML_TPL = """<!doctype html>
<meta charset="utf-8">
<title>Lineage Graph — {mission}</title>
<style>
  body {{ font-family: -apple-system, sans-serif; margin: 0; padding: 0; }}
  header {{ padding: 1rem; background: #2c3e50; color: #fff; }}
  #graph {{ width: 100vw; height: calc(100vh - 80px); border-top: 1px solid #1a252f; }}
  .legend {{ display: inline-block; margin-left: 1.5rem; font-size: 0.85em; color: #ecf0f1; }}
  .swatch {{ display: inline-block; width: 0.8rem; height: 0.8rem; border-radius: 50%; vertical-align: middle; margin-right: 0.3rem; }}
  .agent  {{ background: #f39c12 }}
  .run    {{ background: #3498db }}
  .wd     {{ background: #2ecc71 }}
</style>
<script src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>

<header>
  <strong>Lineage Graph — {mission}</strong>
  <span class="legend"><span class="swatch agent"></span>Agent</span>
  <span class="legend"><span class="swatch run"></span>TaskRun</span>
  <span class="legend"><span class="swatch wd"></span>WorkDocument</span>
</header>
<div id="graph"></div>

<script>
  const nodes = new vis.DataSet({nodes_json});
  const edges = new vis.DataSet({edges_json});
  const container = document.getElementById('graph');
  new vis.Network(container, {{ nodes, edges }}, {{
    physics: {{ stabilization: true }},
    layout: {{ hierarchical: {{ direction: 'LR', sortMethod: 'directed', levelSeparation: 220 }} }},
    nodes: {{ shape: 'dot', size: 14, font: {{ size: 12 }} }},
    edges: {{ arrows: 'to', smooth: {{ type: 'cubicBezier' }} }}
  }});
</script>
"""


def render(lineage_store, mission_id: str | None = None) -> str:
    rows_ai = lineage_store.con.execute("SELECT * FROM agent_instance").fetchall()
    rows_tr = lineage_store.con.execute(
        "SELECT * FROM task_run WHERE (? IS NULL OR mission_id=?)", (mission_id, mission_id)
    ).fetchall()
    rows_wd = lineage_store.wds(mission_id)
    rows_eb = lineage_store.con.execute("SELECT * FROM edge_performed_by").fetchall()
    rows_ep = lineage_store.con.execute("SELECT * FROM edge_produced").fetchall()
    rows_ec = lineage_store.con.execute("SELECT * FROM edge_consumed").fetchall()

    nodes = []
    for r in rows_ai:
        nodes.append({"id": r["instance_id"], "label": r["role_id"], "color": "#f39c12", "group": "agent"})
    for r in rows_tr:
        nodes.append({"id": r["run_id"], "label": r["task_id"], "color": "#3498db", "group": "run"})
    for r in rows_wd:
        nodes.append({"id": r["wd_uid"], "label": f"{r['doc_id']} v{r['version']}", "color": "#2ecc71", "group": "wd"})

    edges = []
    for r in rows_eb:
        edges.append({"from": r["run_id"], "to": r["instance_id"], "label": "performed_by", "color": "#bdc3c7"})
    for r in rows_ep:
        edges.append({"from": r["run_id"], "to": r["wd_uid"], "label": "produced", "color": "#27ae60"})
    for r in rows_ec:
        edges.append({"from": r["wd_uid"], "to": r["run_id"], "label": "consumed", "color": "#e67e22"})

    return HTML_TPL.format(
        mission=html.escape(mission_id or "default"),
        nodes_json=json.dumps(nodes, ensure_ascii=False),
        edges_json=json.dumps(edges, ensure_ascii=False),
    )
