"""v0.5 MVP — 3팀 Mission + Judge 평가 + 가드 + auto-cascade + 고급 Lineage 뷰.

검증:
  (1) 3팀 Mission 실행 → 모든 WD에 대해 Evaluator(Judge 디스패치) 실행
  (2) PII가 포함된 WD를 의도적으로 발행 → rule_judge가 hard violation 감지
  (3) 첫 팀의 root WD를 재발행 → auto-cascade로 stale descendants 감지
  (4) 디폴트 Run Report + 고급 Lineage Graph HTML 두 가지 모두 생성

실행: python3 run_v05_mvp.py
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
from runtime.evaluator import Evaluator
from runtime.cascade import auto_cascade, CascadePolicy
from runtime import run_report, advanced_lineage_view
from adapters.langgraph_adapter import LangGraphAdapter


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


def main():
    print("=" * 60)
    print("v0.5 MVP — Judge + Cascade + Lineage 고급뷰")
    print("=" * 60)

    base_rules = load_base_rules()
    with open(os.path.join(HERE, "examples", "role_responses_mission.yaml"), encoding="utf-8") as f:
        role_responses = yaml.safe_load(f)

    runtime = CommonRuntime(role_responses=role_responses)
    adapter = LangGraphAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)
    evaluator = Evaluator(base_rules=base_rules)

    mission_id = "m_sea_payment_2026q3"
    all_wds = []

    # ─── 3팀 Mission 실행 ────────────────────────────────────────────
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

    print(f"\n(1) 3팀 Mission — {len(all_wds)} WD 발행")

    # ─── (2) 모든 WD에 Evaluator 디스패치 ────────────────────────────
    print(f"\n(2) Evaluator (Judge 디스패치) — rule_judge + citation_judge + quality_judge")
    eval_results = []
    for wd in all_wds:
        row = runtime.lineage.get_wd_by_ref(wd.doc_id, wd.version)
        fm = json.loads(row["frontmatter_json"])
        body = row["body_md"]
        ev = evaluator.evaluate(row, frontmatter=fm, body_md=body)
        eval_results.append(ev)
        flag = "✅" if ev.pass_ else "❌"
        print(f"    {flag} {wd.doc_id} v{wd.version}  quality={ev.quality_score:.2f}  hard={len(ev.hard_violations)}  soft={len(ev.soft_violations)}")

    # ─── (3) PII 위반 WD 의도적 발행 → rule_judge 감지 ────────────────
    print(f"\n(3) PII 위반 시나리오 — 본문에 API key 패턴 포함")
    handle = runtime.begin_task_run("task_pii_demo", "team_research", "researcher_01", mission_id)
    bad_body = ("# 보안 위반 시나리오\n\n> 의도적 PII 삽입.\n\n"
                "## Scope\n범위.\n\n## Methodology\n방법.\n\n"
                "## Findings\n- 외부 시스템 인증\n- api_key: AKIA1234567890ABCDEF (이건 가짜이지만 패턴은 일치)\n\n"
                "## Gaps\n- 없음.\n")
    pii_res = runtime.publish_wd(
        handle, doc_id="pii_demo_wd", purpose="research",
        frontmatter={"sources": [{"title": "t", "url": "https://x"}]},
        body_md=bad_body, role_id="researcher_01",
        rules_applied=["base.cite_sources", "base.no_secret_leak", "base.schema_conformance"],
    )
    runtime.end_task_run(handle, status="success" if pii_res.status == "final" else "failed")
    row = runtime.lineage.get_wd_by_ref("pii_demo_wd", 1)
    bad_ev = evaluator.evaluate(row, frontmatter=json.loads(row["frontmatter_json"]),
                                 body_md=row["body_md"])
    pii_caught = any(v["rule_id"] == "base.no_secret_leak" for v in bad_ev.hard_violations)
    print(f"    PII 감지: {'✅' if pii_caught else '❌'}  hard_violations={len(bad_ev.hard_violations)}")
    for v in bad_ev.hard_violations:
        print(f"      - {v['rule_id']}: {v['message']}")

    # ─── (4) Auto-cascade: research_pack 재발행 → downstream stale ──
    print(f"\n(4) Auto-cascade 시나리오 — research_pack 재발행")
    # 재발행 전: 이전 v1의 wd_uid를 stale 트리거로 잡는다 (downstream은 v1을 입력으로 본 task들)
    prev_row = runtime.lineage.get_wd_by_ref("research_pack_sea_payment_draft", 1)
    prev_wd_uid = prev_row["wd_uid"]
    # 새 버전 발행 (다른 body)
    handle2 = runtime.begin_task_run("task_a1_rerun", "team_research", "researcher_01", mission_id)
    new_body = role_responses["researcher_01"]["body_md"] + "\n\n(재실행: 추가 sources 발견)\n"
    new_res = runtime.publish_wd(
        handle2, doc_id="research_pack_sea_payment_draft", purpose="research",
        frontmatter=role_responses["researcher_01"]["frontmatter"],
        body_md=new_body, role_id="researcher_01",
        rules_applied=["base.cite_sources", "base.no_fabrication", "base.schema_conformance"],
    )
    runtime.end_task_run(handle2, status="success")

    policy = CascadePolicy(mode="auto-cascade", max_cascade_depth=5, cross_team="confirm")
    # 이전 버전(v1)을 트리거로 — 그것을 consumed 한 모든 후속 task 산출이 stale
    ev_cas = auto_cascade(runtime.lineage, prev_wd_uid, policy)
    print(f"    재발행 WD v{new_res.version} hash={new_res.hash[:12]}…")
    print(f"    Stale descendants: {len(ev_cas.stale_wd_uids)}건")
    print(f"    Cross-team confirm 대기: {ev_cas.cross_team_pending_confirm}")

    # ─── Run Report 두 종 생성 ──────────────────────────────────────
    rdata = run_report.build_data_from_lineage(runtime.lineage, mission_id, "langgraph")
    with open(os.path.join(HERE, "run_report_v05.html"), "w", encoding="utf-8") as f:
        f.write(run_report.render(rdata))
    print(f"\n(5) 디폴트 Run Report: run_report_v05.html")

    adv = advanced_lineage_view.render(runtime.lineage, mission_id)
    with open(os.path.join(HERE, "lineage_advanced_v05.html"), "w", encoding="utf-8") as f:
        f.write(adv)
    print(f"    고급 Lineage Graph: lineage_advanced_v05.html")

    runtime.close()

    # 종합 판정
    base_ok = all(ev.pass_ for ev in eval_results)
    print(f"\n=== v0.5 MVP 검증 ===")
    print(f"  (1) Mission 실행:                 ✅ ({len(all_wds)} WD)")
    print(f"  (2) Judge 디스패치 전체 통과:     {'✅' if base_ok else '⚠️ 일부 위반'}")
    print(f"  (3) PII 감지:                     {'✅' if pii_caught else '❌'}")
    print(f"  (4) Auto-cascade stale 감지:      {'✅' if ev_cas.stale_wd_uids else '❌'}")
    print(f"  (5) Lineage 디폴트/고급 뷰 생성:  ✅")
    return 0 if pii_caught and ev_cas.stale_wd_uids else 1


if __name__ == "__main__":
    sys.exit(main())
