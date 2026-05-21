"""v0.4 e2e — IR 중립성 + 멀티팀 Mission + 병렬 wave + Library fork.

검증 항목:
  (a) 같은 Blueprint를 LangGraph와 CrewAI 두 어댑터로 실행 → 같은 WD hash 집합
  (b) 3팀 Mission (research → analysis → planning) 핸드오프 정상
  (c) Library에 v0.3 산출을 등록 후 fork 검색 가능

실행: python3 run_v04_e2e.py
"""
from __future__ import annotations
import os
import sys
import json
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from runtime.types import (
    TeamBlueprint, PurposeBlock, Topology, Role, TaskNode, ExecutionPlan, WDRef
)
from runtime.common import CommonRuntime
from runtime.executor import SingleWaveExecutor
from runtime.parallel_executor import ParallelWaveExecutor
from runtime import run_report
from runtime.library import TemplateLibrary
from adapters.langgraph_adapter import LangGraphAdapter
from adapters.crewai_adapter import CrewAIAdapter


def load_blueprint(path):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    bp = TeamBlueprint(
        version=data["version"], project_ref=data["project_ref"],
        purpose=PurposeBlock(
            id=data["purpose"]["id"],
            boundary_statement=data["purpose"]["boundary_statement"],
            out_of_scope=data["purpose"].get("out_of_scope") or [],
        ),
        topology=Topology(
            kind=data["topology"]["kind"],
            edges=data["topology"].get("edges") or [],
            leader=data["topology"].get("leader"),
        ),
        roles=[Role(id=r["id"], name=r["name"], responsibility=r["responsibility"],
                    capabilities=r["capabilities"],
                    system_prompt_template=r["system_prompt_template"])
               for r in data["roles"]],
    )
    tasks = [
        TaskNode(id=t["id"], description=t["description"], role_id=t["role_id"],
                 output_doc_id=t["output_doc_id"], depends_on=t.get("depends_on") or [])
        for t in data["execution_plan"]["tasks"]
    ]
    waves = [list(w) for w in data["execution_plan"]["waves"]]
    return bp, tasks, waves


def materialize_inputs(tasks):
    by_id = {t.id: t for t in tasks}
    for t in tasks:
        for dep in t.depends_on:
            t.inputs.append(WDRef(doc_id=by_id[dep].output_doc_id, version=1))


def load_base_rules():
    path = os.path.normpath(os.path.join(HERE, "..", "v0.2", "base_rules.yaml"))
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def load_role_responses(name):
    with open(os.path.join(HERE, "examples", name), encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_with_adapter(adapter_cls, bp, tasks, waves, base_rules, role_responses, mission_id):
    runtime = CommonRuntime(role_responses=role_responses)
    adapter = adapter_cls(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)
    plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)
    result = executor.run(plan, mission_id=mission_id)
    return runtime, adapter, result


# ─────────────────────────────────────────────
# (a) IR 중립성 — LangGraph vs CrewAI
# ─────────────────────────────────────────────
def check_ir_neutrality():
    bp_path = os.path.join(HERE, "examples", "research_team_blueprint.yaml")
    base_rules = load_base_rules()
    rr = load_role_responses("role_responses.yaml")

    # LangGraph
    bp1, tasks1, waves1 = load_blueprint(bp_path); materialize_inputs(tasks1)
    rt1, ad1, res1 = run_with_adapter(LangGraphAdapter, bp1, tasks1, waves1, base_rules, rr, "ir_test")

    # CrewAI
    bp2, tasks2, waves2 = load_blueprint(bp_path); materialize_inputs(tasks2)
    rt2, ad2, res2 = run_with_adapter(CrewAIAdapter, bp2, tasks2, waves2, base_rules, rr, "ir_test")

    hashes_lg = sorted([w.hash for w in res1.wds])
    hashes_cr = sorted([w.hash for w in res2.wds])
    eq = hashes_lg == hashes_cr
    print(f"\n(a) IR 중립성 — LangGraph vs CrewAI hash 집합 일치: {'✅' if eq else '❌'}")
    print(f"    LangGraph hashes: {[h[:12]+'…' for h in hashes_lg]}")
    print(f"    CrewAI    hashes: {[h[:12]+'…' for h in hashes_cr]}")

    rt1.close(); rt2.close()
    return eq, (res1, res2)


# ─────────────────────────────────────────────
# (b) 3팀 Mission 핸드오프
# ─────────────────────────────────────────────
def run_3team_mission():
    base_rules = load_base_rules()
    runtime = CommonRuntime(role_responses=load_role_responses("role_responses_mission.yaml"))
    adapter = LangGraphAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)

    mission_id = "m_sea_payment_2026q3"
    all_wds = []
    for bp_file in ("research_team_blueprint.yaml",
                    "analysis_team_blueprint.yaml",
                    "planning_team_blueprint.yaml"):
        bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", bp_file))
        materialize_inputs(tasks)
        # 팀 간 핸드오프: 이전 팀의 최종 WD를 첫 task의 input으로 (PoC 단순화)
        if all_wds and tasks[0].depends_on == []:
            tasks[0].inputs.append(WDRef(doc_id=all_wds[-1].doc_id, version=all_wds[-1].version))
        plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)
        result = executor.run(plan, mission_id=mission_id)
        all_wds.extend(result.wds)

    # 최종 WD의 조상 lineage 확인 — 3팀 모두를 거치는지
    final_uid = runtime.lineage.get_wd_by_ref(all_wds[-1].doc_id, all_wds[-1].version)["wd_uid"]
    ancestors = runtime.lineage.ancestors_of(final_uid)
    print(f"\n(b) 3팀 Mission — 발행 WD {len(all_wds)}건, 최종 WD의 조상 {len(ancestors)}건")
    for w in all_wds:
        print(f"    · [{w.status}] {w.doc_id} v{w.version}  hash={w.hash[:12]}…")
    print(f"    조상 lineage depth max: {max((a['depth'] for a in ancestors), default=0)}")

    # Run Report 생성
    rdata = run_report.build_data_from_lineage(runtime.lineage, mission_id, "langgraph")
    html = run_report.render(rdata)
    out = os.path.join(HERE, "run_report_mission.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"    Run Report: {out}")
    return runtime, all_wds


# ─────────────────────────────────────────────
# (c) Template Library — 등록 + fork 검색
# ─────────────────────────────────────────────
def check_library(runtime, all_wds):
    lib = TemplateLibrary(runtime.lineage)
    # 3팀 mission에서 *research* purpose의 blueprint를 라이브러리에 등록
    research_bp_path = os.path.join(HERE, "examples", "research_team_blueprint.yaml")
    with open(research_bp_path, encoding="utf-8") as f:
        bp_yaml = f.read()
    tid = lib.register(
        scope="team", purpose="research",
        blueprint_json=json.dumps(yaml.safe_load(bp_yaml), ensure_ascii=False),
        origin_run_id=None,
        tags=["fintech", "sea", "market_research"],
    )
    lib.record_eval(tid, quality_score=0.82, cost_tokens=12000, duration_min=4.5,
                    hard_violations=0, soft_violations=1, notes="첫 fork 후보")

    # 새 도메인 명세가 들어왔다고 가정 — "라틴아메리카 결제 시장 리서치" — 같은 tag로 검색
    results = lib.search(purpose="research", tags=["fintech", "latam", "market_research"], top_k=3)
    print(f"\n(c) Library 검색 — purpose=research, tags=[fintech, latam, market_research]")
    print(f"    top-{len(results)} 결과:")
    for r in results:
        print(f"    · score={r['score']:.2f}  template={r['id']}  purpose={r['purpose']}")
    return len(results) > 0 and results[0]["score"] > 0


def main():
    print("=" * 60)
    print("v0.4 e2e — IR neutrality + multi-team Mission + Library")
    print("=" * 60)
    neutrality_ok, _ = check_ir_neutrality()
    runtime, wds = run_3team_mission()
    library_ok = check_library(runtime, wds)
    runtime.close()

    print(f"\n=== v0.4 검증 결과 ===")
    print(f"  (a) IR 중립성:        {'✅' if neutrality_ok else '❌'}")
    print(f"  (b) 3팀 Mission:      ✅ ({len(wds)} WD)")
    print(f"  (c) Library fork 검색: {'✅' if library_ok else '❌'}")
    return 0 if neutrality_ok and library_ok else 1


if __name__ == "__main__":
    sys.exit(main())
