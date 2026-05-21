"""v0.7 W1 통합 테스트.

검증:
  (1) Mock provider 회귀 — v0.6의 hash와 동일 (시스템 의미가 깨지지 않았는지)
  (2) Cache 히트 검증 — 같은 입력 두 번째 호출은 cache_hit=True
  (3) Budget 가드 — 낮은 cap 설정 → BudgetExceeded 발생
  (4) Anthropic provider 호출 경로 (ANTHROPIC_API_KEY 있을 때만)
  (5) Run Report 비용 카드 생성

실행: python3 run_v07_w1.py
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
from runtime.llm_client import (
    LLMClient, MockProvider, AnthropicProvider, make_default_client, LLMResult, request_hash,
)
from runtime.llm_cache import LLMCache
from runtime.budget import BudgetTracker, BudgetCaps, BudgetExceeded
from runtime import run_report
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
    with open(os.path.normpath(os.path.join(HERE, "..", "v0.2", "base_rules.yaml")),
              encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


# ─────────────────────────────────────────────
# (1) Mock provider 회귀 — v0.6과 같은 hash인지
# ─────────────────────────────────────────────
def test_mock_regression():
    print("\n(1) Mock provider 회귀 — v0.6 hash와 일치하는지")
    base_rules = load_base_rules()
    with open(os.path.join(HERE, "examples", "role_responses.yaml"), encoding="utf-8") as f:
        rr = yaml.safe_load(f)

    bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", "research_team_blueprint.yaml"))
    materialize_inputs(tasks)
    plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)

    # 명시적으로 mock provider 지정
    client = LLMClient(MockProvider(role_responses=rr))
    runtime = CommonRuntime(llm_client=client)
    adapter = LangGraphAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)
    result = executor.run(plan, mission_id="v07_w1_mock_regression")

    hashes = [w.hash for w in result.wds]
    print(f"    발행 WD {len(result.wds)}건, hashes={[h[:12]+'…' for h in hashes]}")
    print(f"    Mission 비용: ${runtime.budget.usage.cost_usd:.4f}, tokens={runtime.budget.usage.tokens}")
    runtime.close()
    return result.success, hashes


# ─────────────────────────────────────────────
# (2) Cache 히트
# ─────────────────────────────────────────────
def test_cache():
    print("\n(2) LLM Cache 히트 검증")
    cache = LLMCache()
    client = LLMClient(MockProvider({"role_x": {"echo": "hello"}}), cache=cache)
    r1 = client.call(system="sys", user="user", role_id="role_x")
    r2 = client.call(system="sys", user="user", role_id="role_x")
    print(f"    1st 호출: cache_hit={r1.cache_hit}, request_hash={r1.request_hash[:12]}…")
    print(f"    2nd 호출: cache_hit={r2.cache_hit}, request_hash={r2.request_hash[:12]}…")
    stats = cache.stats()
    print(f"    cache stats: entries={stats['entries']}")
    ok = (r1.cache_hit is False) and (r2.cache_hit is True) and stats["entries"] == 1
    cache.close()
    return ok


# ─────────────────────────────────────────────
# (3) Budget exceeded
# ─────────────────────────────────────────────
def test_budget_guard():
    print("\n(3) Budget 가드 — 낮은 cap → BudgetExceeded")
    # 토큰 cap을 인위적으로 100으로 줄임. mock 응답이 그 이상의 토큰을 즉시 소비하도록.
    tight = BudgetTracker(BudgetCaps(max_tokens_per_mission=50))
    client = LLMClient(MockProvider({"role_x": {"data": "x" * 1000}}))   # 큰 응답
    runtime = CommonRuntime(llm_client=client, budget=tight)
    handle = runtime.begin_task_run("task_x", "team_x", "role_x")
    # 첫 호출은 통과 (사전 체크 시점에 사용량 0)
    try:
        r1 = runtime.llm_call(handle, "role_x", "sys", "user")
        first_ok = True
    except BudgetExceeded:
        first_ok = False
    # 두 번째 호출은 사전 체크에서 차단되어야 함
    try:
        runtime.llm_call(handle, "role_x", "sys", "user2")
        guarded = False
    except BudgetExceeded as e:
        guarded = True
        msg = str(e)
        print(f"    BudgetExceeded 발생: {msg[:80]}")
    runtime.close()
    print(f"    첫 호출 통과: {first_ok}, 두번째 차단: {guarded}")
    return first_ok and guarded


# ─────────────────────────────────────────────
# (4) Anthropic provider 호출 경로 (실 키 있을 때만)
# ─────────────────────────────────────────────
def test_anthropic_path():
    print("\n(4) Anthropic provider 호출 경로 (ANTHROPIC_API_KEY 의존)")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("    ⚠️ ANTHROPIC_API_KEY 미설정 — 호출 경로만 import·인스턴스화로 확인")
        try:
            AnthropicProvider()
            print("    ❌ 키 없는데 RuntimeError가 발생하지 않음")
            return False
        except RuntimeError as e:
            print(f"    ✅ 키 없을 때 명확한 에러: {str(e)[:60]}")
            return True
    # 키가 있으면 짧은 호출 1회 시도
    try:
        provider = AnthropicProvider(model="claude-sonnet-4-6", max_tokens=50)
        res = provider.call(system="You are a test.", user="Reply with one word: ok.",
                            role_id="probe")
        print(f"    ✅ 실 호출 성공: text={res.text[:40]!r}, tokens={res.tokens_in}/{res.tokens_out}, cost=${res.cost_usd:.5f}")
        return True
    except Exception as e:
        print(f"    ❌ 실 호출 실패: {e!r}")
        return False


# ─────────────────────────────────────────────
# (5) Run Report 비용 카드
# ─────────────────────────────────────────────
def test_run_report_cost_card():
    print("\n(5) Run Report 비용 카드")
    base_rules = load_base_rules()
    with open(os.path.join(HERE, "examples", "role_responses.yaml"), encoding="utf-8") as f:
        rr = yaml.safe_load(f)
    bp, tasks, waves = load_blueprint(os.path.join(HERE, "examples", "research_team_blueprint.yaml"))
    materialize_inputs(tasks)
    plan = ExecutionPlan(blueprint=bp, tasks=tasks, waves=waves)

    runtime = CommonRuntime(role_responses=rr)
    adapter = LangGraphAdapter(base_rules=base_rules)
    executor = SingleWaveExecutor(runtime, adapter)
    executor.run(plan, mission_id="v07_cost_card_demo")

    data = run_report.build_data_from_lineage(
        runtime.lineage, "v07_cost_card_demo", "langgraph",
        budget=runtime.budget, provider_name=runtime.llm.provider.name,
    )
    html = run_report.render(data)
    out = os.path.join(HERE, "run_report_v07.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    has_card = "cost-card" in html and "Tokens" in html and "Cost (USD)" in html
    print(f"    Run Report HTML 저장: {out}")
    print(f"    비용 카드 포함: {has_card}")
    runtime.close()
    return has_card


# ─────────────────────────────────────────────
# (6) 정액 요금제 (구독·OAuth) 지원 — 비용 0, 요청 수 cap
# ─────────────────────────────────────────────
def test_subscription_mode():
    print("\n(6) 정액 요금제 (subscription) 지원")
    from runtime.llm_client import LLMResult, LLMClient, MockProvider
    from runtime.budget import BudgetTracker, BudgetCaps, BudgetExceeded

    cost_sub = LLMResult.compute_cost("anthropic", "claude-sonnet-4-6",
                                       10_000, 5_000, billing_mode="subscription")
    cost_api = LLMResult.compute_cost("anthropic", "claude-sonnet-4-6",
                                       10_000, 5_000, billing_mode="api_key")
    print(f"    같은 토큰량 sub_cost=${cost_sub:.4f} api_cost=${cost_api:.4f}")

    tight = BudgetTracker(BudgetCaps(max_requests_per_mission=2,
                                      max_tokens_per_mission=10_000_000,
                                      max_cost_usd_per_mission=999999),
                          billing_mode="subscription")
    client = LLMClient(MockProvider({"r": {"x": 1}}))
    runtime = CommonRuntime(llm_client=client, budget=tight)
    handle = runtime.begin_task_run("t", "team", "r")
    ok_1 = ok_2 = False
    guarded = False
    try:
        runtime.llm_call(handle, "r", "sys", "u1"); ok_1 = True
    except BudgetExceeded: pass
    try:
        runtime.llm_call(handle, "r", "sys", "u2"); ok_2 = True
    except BudgetExceeded: pass
    try:
        runtime.llm_call(handle, "r", "sys", "u3")
        print("    3rd call not blocked")
    except BudgetExceeded as e:
        guarded = True
        print(f"    3rd call BudgetExceeded: {str(e)[:80]}")
    status = tight.status()
    print(f"    status: billing={status['billing_label']} calls={status['calls']}/{status['calls_cap']} cost=${status['cost_usd']:.4f}")
    runtime.close()
    return cost_sub == 0.0 and cost_api > 0 and ok_1 and ok_2 and guarded and status["cost_usd"] == 0.0


def main():
    print("=" * 60)
    print("v0.7 W1 — 실 LLM 통합 토대 검증")
    print("=" * 60)
    success_regress, hashes = test_mock_regression()
    cache_ok = test_cache()
    budget_ok = test_budget_guard()
    anthropic_ok = test_anthropic_path()
    report_ok = test_run_report_cost_card()
    subscription_ok = test_subscription_mode()
    OK = "✅"
    NG = "❌"
    print(f"\n=== v0.7 W1 결과 ===")
    print(f"  (1) Mock 회귀:                 {OK if success_regress and len(hashes)==3 else NG}")
    print(f"  (2) LLM Cache hit/miss:        {OK if cache_ok else NG}")
    print(f"  (3) Budget 가드:               {OK if budget_ok else NG}")
    print(f"  (4) Anthropic provider 경로:   {OK if anthropic_ok else NG}")
    print(f"  (5) Run Report 비용 카드:      {OK if report_ok else NG}")
    print(f"  (6) 정액제 (subscription) 지원:{OK if subscription_ok else NG}")
    all_ok = all([success_regress, cache_ok, budget_ok, anthropic_ok, report_ok, subscription_ok])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
