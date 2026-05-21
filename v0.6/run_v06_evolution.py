"""v0.6 — AutoGen 어댑터 + Promotion Cycle 첫 가동.

검증:
  (1) 같은 IR(3팀 Mission)을 LangGraph / CrewAI / AutoGen 세 어댑터에 통과 → 동일 hash 집합
  (2) Extras kind=meeting_notes 를 12개 다른 team_id로 적재 → promotion candidate 감지

실행: python3 run_v06_evolution.py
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
from runtime.promotion_cycle import scan_extras
from adapters.langgraph_adapter import LangGraphAdapter
from adapters.crewai_adapter import CrewAIAdapter
from adapters.autogen_adapter import AutoGenAdapter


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
    tasks = [TaskNode(id=t["id"], description=t["description"], role_id=t["role_id"],
                      output_doc_id=t["output_doc_id"], depends_on=t.get("depends_on") or [])
             for t in data["execution_plan"]["tasks"]]
    waves = [list(w) for w in data["execution_plan"]["waves"]]
    return bp, tasks, waves


def materialize_inputs(tasks):
    by_id = {t.id: t for t in tasks}
    for t in tasks:
        for dep in t.depends_on:
            t.inputs.append(WDRef(doc_id=by_id[dep].output_doc_id, version=1))


def load_base_rules():
    with open(os.path.normpath(os.path.join(HERE, "..", "v0.2", "base_rules.yaml")), encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def run_mission(adapter_cls, base_rules, role_responses, mission_id):
    runtime = CommonRuntime(role_responses=role_responses)
    adapter = adapter_cls(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)
    all_wds = []
    for bp_file in ("research_team_blueprint.yaml",
                    "analysis_team_blueprint.yaml",
                    "planning_team_blueprint.yaml"):
        bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", bp_file))
        materialize_inputs(tasks)
        if all_wds and tasks[0].depends_on == []:
            tasks[0].inputs.append(WDRef(doc_id=all_wds[-1].doc_id, version=all_wds[-1].version))
        plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)
        result = executor.run(plan, mission_id=mission_id)
        all_wds.extend(result.wds)
    return runtime, all_wds


def main():
    print("=" * 60)
    print("v0.6 — AutoGen 추가 + IR 중립성 3-adapter 검증 + Promotion Cycle")
    print("=" * 60)

    base_rules = load_base_rules()
    with open(os.path.join(HERE, "examples", "role_responses_mission.yaml"), encoding="utf-8") as f:
        role_responses = yaml.safe_load(f)

    # ─── (1) 3-adapter IR 중립성 ─────────────────────────────────────
    print(f"\n(1) 3개 어댑터 IR 중립성")
    results = {}
    # 동일 mission_id 사용 — frontmatter.producer.mission_id 동일하게 유지해야 hash 비교 의미 있음
    for name, cls in (("langgraph", LangGraphAdapter),
                      ("crewai", CrewAIAdapter),
                      ("autogen", AutoGenAdapter)):
        rt, wds = run_mission(cls, base_rules, role_responses, "ir3_test")
        hashes = sorted(w.hash for w in wds)
        results[name] = hashes
        print(f"    {name}: {len(wds)} WD, hashes={[h[:10]+'…' for h in hashes]}")
        rt.close()

    # 두 어댑터씩 비교
    triples_equal = (results["langgraph"] == results["crewai"] == results["autogen"])
    print(f"\n    LangGraph == CrewAI: {'✅' if results['langgraph'] == results['crewai'] else '❌'}")
    print(f"    CrewAI    == AutoGen: {'✅' if results['crewai'] == results['autogen'] else '❌'}")
    print(f"    3-way     동등: {'✅' if triples_equal else '❌'}")

    # ─── (2) Promotion Cycle — Extras 누적 후 임계 검사 ──────────────
    print(f"\n(2) Promotion Cycle — Extras kind 누적 후 임계 검사")
    runtime = CommonRuntime(role_responses=role_responses)
    # 12개 다른 team_id로 meeting_notes Extra WD를 발행 (임계 10팀 초과)
    base_fm_research = {
        "sources": [{"title": "x", "url": "https://x"}],
    }
    research_body = ("# 회의 + 리서치\n\n> meeting_notes Extra 포함.\n\n"
                     "## Scope\n범위.\n\n## Methodology\n방법.\n\n"
                     "## Findings\n- 핵심 결정.\n\n## Gaps\n- 없음.\n")

    for i in range(1, 13):  # 12 teams
        team_id = f"team_{i:02d}"
        handle = runtime.begin_task_run(f"task_meet_{i}", team_id, "lead", f"m_extras_{i}")
        fm = dict(base_fm_research)
        fm["extras"] = {
            "enabled": True,
            "rationale": "회의록 형태가 standard sections와 별개로 보존되어야 함",
            "items": [{"id": f"meet_{i}", "kind": "meeting_notes",
                       "body": {"date": "2026-05-21", "decisions": ["…"]}}],
            "approved_by": {"user_confirm": True},
        }
        runtime.publish_wd(
            handle, doc_id=f"meet_pack_{i:02d}", purpose="research",
            frontmatter=fm, body_md=research_body, role_id="lead",
            rules_applied=["base.cite_sources", "base.schema_conformance"],
        )
        runtime.end_task_run(handle, status="success")

    candidates = scan_extras(runtime.lineage, window_days=30, team_threshold=10)
    print(f"    승격 후보 ({len(candidates)}건):")
    for c in candidates:
        print(f"      · kind={c.kind}  teams={c.distinct_teams}  occurrences={c.occurrences}")

    promotion_ok = len(candidates) > 0 and any(c.kind == "meeting_notes" for c in candidates)
    runtime.close()

    # ─── 종합 ─────────────────────────────────────────────────────────
    print(f"\n=== v0.6 검증 ===")
    print(f"  (1) 3-adapter IR 중립성:       {'✅' if triples_equal else '❌'}")
    print(f"  (2) Extras → 표준 승격 사이클: {'✅' if promotion_ok else '❌'}")
    return 0 if triples_equal and promotion_ok else 1


if __name__ == "__main__":
    sys.exit(main())
