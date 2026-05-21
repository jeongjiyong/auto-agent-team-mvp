"""v1.0 CLI — 자연어 명세 1건 → 자동 Mission 구성 → 실행 → Run Report.

사용:
    python3 cli_run.py spec.md [--out-dir ./output] [--provider mock|anthropic|openai]

베타 사용자 워크플로우:
    1. spec.md 작성 (# 제목, ## 목표, ## 산출물, ## 제약)
    2. (선택) export ANTHROPIC_API_KEY=... 또는 CLAUDE_CODE_OAUTH_TOKEN=...
    3. python3 cli_run.py spec.md
    4. ./output/ 에서 run_report.html 열어 결과 확인
"""
from __future__ import annotations
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from runtime.l1_ingestor import ingest
from runtime.l2_analyzer import analyze
from runtime.l3_composer import compose
from runtime.types import (
    TeamBlueprint, PurposeBlock, Topology, Role, TaskNode, ExecutionPlan, WDRef
)
from runtime.common import CommonRuntime
from runtime.executor import SingleWaveExecutor
from runtime.llm_client import LLMClient, MockProvider, make_default_client
from runtime.llm_cache import LLMCache
from runtime.budget import BudgetTracker, BudgetCaps
from runtime import run_report
from adapters.langgraph_real_adapter import LangGraphRealAdapter
import yaml


def _bp_dict_to_obj(d):
    bp = TeamBlueprint(
        version=d["version"], project_ref=d["project_ref"],
        purpose=PurposeBlock(
            id=d["purpose"]["id"],
            boundary_statement=d["purpose"]["boundary_statement"],
            out_of_scope=d["purpose"].get("out_of_scope") or [],
        ),
        topology=Topology(
            kind=d["topology"]["kind"],
            edges=d["topology"].get("edges") or [],
            leader=d["topology"].get("leader"),
        ),
        roles=[Role(id=r["id"], name=r["name"], responsibility=r["responsibility"],
                    capabilities=r["capabilities"],
                    system_prompt_template=r["system_prompt_template"])
               for r in d["roles"]],
    )
    tasks = [TaskNode(id=t["id"], description=t["description"], role_id=t["role_id"],
                      output_doc_id=t["output_doc_id"], depends_on=t.get("depends_on") or [])
             for t in d["execution_plan"]["tasks"]]
    waves = [list(w) for w in d["execution_plan"]["waves"]]
    return bp, tasks, waves


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec_path")
    parser.add_argument("--out-dir", default="./output")
    parser.add_argument("--provider", default=None)
    parser.add_argument("--mock-responses", default=None,
                        help="role_responses.yaml 경로 (mock 모드용)")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    with open(args.spec_path, encoding="utf-8") as f:
        text = f.read()

    print("=" * 60)
    print(f"v1.0 — Automated team composition: {args.spec_path}")
    print("=" * 60)

    # L1
    spec = ingest(text)
    print(f"\n[L1] Title: {spec.title}")
    print(f"     Goals: {len(spec.goals)}  Deliverables: {len(spec.deliverables)}  Tags: {spec.domain_tags}")

    # L2
    v02_dir = os.path.normpath(os.path.join(HERE, "..", "v0.2"))
    l2 = analyze(spec, v02_dir=v02_dir)
    print(f"\n[L2] Purposes: {l2.purposes}")
    print(f"     Capabilities: {sorted(l2.capability_demand.keys())}")
    if l2.open_questions:
        print(f"     OPEN QUESTIONS: {l2.open_questions}")

    # L3
    mission = compose(l2, v02_dir=v02_dir)
    print(f"\n[L3] Mission '{mission['mission_id']}' — {len(mission['teams'])} teams")
    for t in mission["teams"]:
        roles = [r["id"] for r in t["roles"]]
        print(f"     · team purpose={t['purpose']['id']}  roles={roles}")

    # Save Blueprint
    bp_path = os.path.join(args.out_dir, "mission_blueprint.yaml")
    with open(bp_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(mission, f, allow_unicode=True, sort_keys=False)
    print(f"\n[L3] Saved blueprint: {bp_path}")

    # L4+L5
    # base rules
    with open(os.path.normpath(os.path.join(v02_dir, "base_rules.yaml")), encoding="utf-8") as f:
        base_rules = yaml.safe_load(f)["rules"]

    # LLM client + cache + budget
    cache = LLMCache(os.path.join(args.out_dir, "llm_cache.db"))
    if args.provider:
        if args.provider == "mock":
            rr = {}
            if args.mock_responses:
                with open(args.mock_responses, encoding="utf-8") as f:
                    rr = yaml.safe_load(f)
            llm = LLMClient(MockProvider(rr), cache=cache)
        else:
            llm = make_default_client(provider_name=args.provider, cache=cache)
    else:
        # 자동 분기: 키 있으면 실 LLM, 없으면 mock
        rr = {}
        if args.mock_responses:
            with open(args.mock_responses, encoding="utf-8") as f:
                rr = yaml.safe_load(f)
        llm = make_default_client(role_responses=rr, cache=cache)

    budget = BudgetTracker(
        BudgetCaps(max_tokens_per_mission=500_000,
                   max_minutes_per_mission=60,
                   max_cost_usd_per_mission=5.0,
                   max_requests_per_mission=500),
        billing_mode="subscription" if (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
                                         or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
                                    else "api_key",
    )
    runtime = CommonRuntime(
        db_path=os.path.join(args.out_dir, "lineage.db"),
        llm_client=llm, budget=budget,
    )

    adapter = LangGraphRealAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)

    print(f"\n[L4/L5] Provider: {llm.provider.name} / Billing: {budget.billing_mode}")

    all_wds = []
    for team_d in mission["teams"]:
        bp, tasks, waves = _bp_dict_to_obj(team_d)
        # 팀 간 핸드오프 — 이전 팀의 최종 WD를 첫 task의 input으로
        by_id = {t.id: t for t in tasks}
        for t in tasks:
            for dep in t.depends_on:
                t.inputs.append(WDRef(doc_id=by_id[dep].output_doc_id, version=1))
        if all_wds and tasks[0].depends_on == []:
            tasks[0].inputs.append(WDRef(doc_id=all_wds[-1].doc_id, version=all_wds[-1].version))
        plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)
        result = executor.run(plan, mission_id=mission["mission_id"])
        print(f"     team {bp.purpose.id}: {len(result.wds)} WD")
        all_wds.extend(result.wds)

    # Run Report
    data = run_report.build_data_from_lineage(
        runtime.lineage, mission["mission_id"], adapter.name,
        budget=budget, provider_name=llm.provider.name,
    )
    html = run_report.render(data)
    report_path = os.path.join(args.out_dir, "run_report.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n[Done] {len(all_wds)} WDs published")
    print(f"       Run Report: {report_path}")
    status = budget.status()
    print(f"       Budget: tokens={status['tokens']}/{status['tokens_cap']} cost=${status['cost_usd']:.4f}/${status['cost_usd_cap']}")
    runtime.close()
    cache.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
