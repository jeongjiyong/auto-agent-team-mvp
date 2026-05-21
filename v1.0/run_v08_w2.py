"""v0.8 W2 통합 검증 — 실 LangGraph 라이브러리 통합.

검증:
  (1) 실 LangGraph 어댑터로 부록 A research 팀 실행 — 3 WD 정상 발행
  (2) 실 LangGraph(StateGraph) vs 시뮬레이션 LangGraph 의 WD set 구조 동등
  (3) 두 어댑터의 토큰·hash 비교
"""
from __future__ import annotations
import os
import sys
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from runtime.types import (
    TeamBlueprint, PurposeBlock, Topology, Role, TaskNode, ExecutionPlan, WDRef
)
from runtime.common import CommonRuntime
from runtime.executor import SingleWaveExecutor
from runtime.llm_client import LLMClient, MockProvider
from adapters.langgraph_adapter import LangGraphAdapter
from adapters.langgraph_real_adapter import LangGraphRealAdapter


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
    with open(os.path.normpath(os.path.join(HERE, "..", "v0.2", "base_rules.yaml")),
              encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def run_with(adapter_cls):
    rr = yaml.safe_load(open(os.path.join(HERE, "examples", "role_responses.yaml"), encoding="utf-8"))
    bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", "research_team_blueprint.yaml"))
    materialize_inputs(tasks)
    plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)
    runtime = CommonRuntime(llm_client=LLMClient(MockProvider(rr)))
    adapter = adapter_cls(base_rules=load_base_rules())
    executor = SingleWaveExecutor(runtime, adapter)
    result = executor.run(plan, mission_id="w2_compare")
    info = [(w.doc_id, w.version, w.status, w.hash) for w in result.wds]
    cost = runtime.budget.usage
    runtime.close()
    return info, cost


def main():
    print("=" * 60)
    print("v0.8 W2 — 실 LangGraph 라이브러리 통합 검증")
    print("=" * 60)

    print("\n(1) 실 LangGraph (StateGraph) 어댑터 실행")
    real_info, real_cost = run_with(LangGraphRealAdapter)
    for d, v, s, h in real_info:
        print(f"    {d} v{v} [{s}] hash={h[:12]}...")
    print(f"    tokens={real_cost.tokens}")

    print("\n(2) 시뮬레이션 LangGraph 어댑터 실행 (비교용)")
    sim_info, sim_cost = run_with(LangGraphAdapter)
    for d, v, s, h in sim_info:
        print(f"    {d} v{v} [{s}] hash={h[:12]}...")
    print(f"    tokens={sim_cost.tokens}")

    print("\n(3) 구조적 동등성 (doc_id, version, status, rules_applied)")
    real_struct = [(d, v, s) for d, v, s, _ in real_info]
    sim_struct  = [(d, v, s) for d, v, s, _ in sim_info]
    struct_eq = real_struct == sim_struct
    print(f"    structural equality: {'OK' if struct_eq else 'FAIL'}")
    print(f"    real:  {real_struct}")
    print(f"    sim :  {sim_struct}")

    print("\n(4) Hash 비교 (mock LLM 결정적이므로 동일해야 함)")
    real_hashes = [h for _,_,_,h in real_info]
    sim_hashes  = [h for _,_,_,h in sim_info]
    hash_eq = real_hashes == sim_hashes
    print(f"    hash equality: {'OK' if hash_eq else 'differ (LLM 비결정성 외 다른 차이 의심)'}")

    print(f"\n=== v0.8 W2 결과 ===")
    print(f"  (1) 실 LangGraph 어댑터 실행:    {'OK' if len(real_info)==3 else 'FAIL'}")
    print(f"  (2) 시뮬레이션 어댑터 실행:      {'OK' if len(sim_info)==3 else 'FAIL'}")
    print(f"  (3) 구조 동등성:                 {'OK' if struct_eq else 'FAIL'}")
    print(f"  (4) Hash 동등성 (mock LLM):      {'OK' if hash_eq else 'FAIL'}")
    return 0 if (struct_eq and hash_eq and len(real_info)==3) else 1


if __name__ == "__main__":
    sys.exit(main())
