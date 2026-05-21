"""v0.3 PoC end-to-end runner.

부록 A Team A (purpose=research) Blueprint를 LangGraph 어댑터로 실행 →
final WD 3건 + Lineage 완전 + Run Report HTML 자동 생성 + hash 결정성.

실행:
    python3 run_e2e.py
"""
from __future__ import annotations
import os
import sys
import json
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # v0.3 자체를 path에 두어 'runtime', 'adapters' import 가능

from runtime.types import (
    TeamBlueprint, PurposeBlock, Topology, Role, TaskNode, ExecutionPlan, WDRef
)
from runtime.common import CommonRuntime
from runtime.mock_llm import MockLLM
from runtime.executor import SingleWaveExecutor
from runtime import run_report
from adapters.langgraph_adapter import LangGraphAdapter


def load_blueprint(path: str) -> tuple[TeamBlueprint, list[TaskNode], list[list[str]]]:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    purpose = PurposeBlock(
        id=data["purpose"]["id"],
        boundary_statement=data["purpose"]["boundary_statement"],
        out_of_scope=data["purpose"].get("out_of_scope") or [],
    )
    topo = Topology(
        kind=data["topology"]["kind"],
        edges=data["topology"].get("edges") or [],
        leader=data["topology"].get("leader"),
    )
    roles = [
        Role(
            id=r["id"], name=r["name"], responsibility=r["responsibility"],
            capabilities=r["capabilities"],
            system_prompt_template=r["system_prompt_template"],
        )
        for r in data["roles"]
    ]
    bp = TeamBlueprint(
        version=data["version"], project_ref=data["project_ref"],
        purpose=purpose, topology=topo, roles=roles,
    )
    tasks = [
        TaskNode(
            id=t["id"], description=t["description"], role_id=t["role_id"],
            output_doc_id=t["output_doc_id"],
            depends_on=t.get("depends_on") or [],
        )
        for t in data["execution_plan"]["tasks"]
    ]
    waves = [list(w) for w in data["execution_plan"]["waves"]]
    return bp, tasks, waves


def load_base_rules() -> list[dict]:
    """v0.2 base_rules.yaml 적재 (compiles_to 까지 포함)."""
    path = os.path.normpath(os.path.join(HERE, "..", "v0.2", "base_rules.yaml"))
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def load_role_responses() -> dict:
    with open(os.path.join(HERE, "examples", "role_responses.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    print("=" * 60)
    print("v0.3 PoC — LangGraph adapter end-to-end (mocked LLM)")
    print("=" * 60)

    # 1. load
    bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", "research_team_blueprint.yaml"))
    base_rules = load_base_rules()
    role_responses = load_role_responses()

    # 2. resolve task inputs from previous outputs
    # task_a2 가 task_a1 결과를 입력으로, task_a3 가 task_a2 결과를 입력으로
    task_by_id = {t.id: t for t in tasks}
    for t in tasks:
        for dep_id in t.depends_on:
            prev = task_by_id[dep_id]
            t.inputs.append(WDRef(doc_id=prev.output_doc_id, version=1))  # v1 가정 (단일 실행)

    # 3. plan
    plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)

    # 4. runtime + adapter
    runtime = CommonRuntime(role_responses=role_responses)
    adapter = LangGraphAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)

    # 5. execute
    mission_id = bp.project_ref
    result = executor.run(plan, mission_id=mission_id)

    # 6. print summary
    print(f"\n실행 성공: {result.success}")
    if result.error:
        print(f"오류: {result.error}")
    print(f"\n발행 WD ({len(result.wds)}건):")
    for wd in result.wds:
        print(f"  · {wd.doc_id} v{wd.version}  [{wd.status}]  hash={wd.hash[:16]}…")

    # 7. ancestors CTE (final WD 기준)
    final_wd = result.wds[-1]
    final_row = runtime.lineage.get_wd_by_ref(final_wd.doc_id, final_wd.version)
    ancestors = runtime.lineage.ancestors_of(final_row["wd_uid"])
    print(f"\n최종 WD '{final_wd.doc_id}' 의 조상 lineage:")
    for a in ancestors:
        print(f"  · depth={a['depth']}  wd_uid={a['wd_uid']}")

    # 8. Run Report HTML
    rdata = run_report.build_data_from_lineage(runtime.lineage, mission_id, adapter.name)
    html = run_report.render(rdata)
    out_path = os.path.join(HERE, "run_report.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nRun Report 저장: {out_path}")

    # 9. 결정성 — 두 번째 실행과 hash 동일성 검증
    runtime2 = CommonRuntime(role_responses=role_responses)
    executor2 = SingleWaveExecutor(runtime2, LangGraphAdapter(base_rules=base_rules))
    bp2, tasks2, waves2 = load_blueprint(os.path.join(HERE, "examples", "research_team_blueprint.yaml"))
    task_by_id2 = {t.id: t for t in tasks2}
    for t in tasks2:
        for dep_id in t.depends_on:
            t.inputs.append(WDRef(doc_id=task_by_id2[dep_id].output_doc_id, version=1))
    plan2 = ExecutionPlan(blueprint=bp2, tasks=tasks2, waves=waves2)
    result2 = executor2.run(plan2, mission_id=mission_id)
    hashes1 = [w.hash for w in result.wds]
    hashes2 = [w.hash for w in result2.wds]
    deterministic = hashes1 == hashes2
    print(f"\n결정성 검증 — 두 실행의 hash 일치: {'✅' if deterministic else '❌'}")
    if not deterministic:
        for i, (h1, h2) in enumerate(zip(hashes1, hashes2)):
            print(f"  task {i}: {h1[:12]} vs {h2[:12]} → {'OK' if h1 == h2 else 'DIFF'}")

    runtime.close()
    runtime2.close()

    return 0 if result.success and deterministic else 1


if __name__ == "__main__":
    sys.exit(main())
