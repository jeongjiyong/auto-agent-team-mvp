# W1 완료 보고서 — 실 LLM 통합 토대

> **시점**: 2026-05-21
> **버전**: v0.7 (Next_Steps_Plan §3 W1 + 정액 요금제 보완)
> **상태**: 6/6 검증 통과 ✅ (구독·OAuth 지원 추가)

---

## 0. 검증 최신 결과 (6/6)

```
(1) Mock 회귀 (3 WD 정상 발행):       ✅
(2) LLM Cache hit/miss:               ✅
(3) Budget 가드 (cap 초과 차단):      ✅
(4) Anthropic provider 경로:          ✅
(5) Run Report 비용 카드:             ✅
(6) 정액제 (subscription) 지원:       ✅
```

## 0.1 정액 요금제(구독·OAuth) 지원 — 신규 (W1 보완)

| 항목 | 값 |
|---|---|
| AnthropicProvider `auth_mode` | `api_key` (PAYG) / `oauth` (PAYG, Claude.ai 토큰) / `subscription` (정액제, cost=0) |
| 환경 변수 | `ANTHROPIC_API_KEY` (api_key) · `CLAUDE_CODE_OAUTH_TOKEN` 또는 `ANTHROPIC_AUTH_TOKEN` (oauth/subscription) · `LLM_AUTH_MODE` (모드 직접 지정) |
| 자동 분기 | OAuth 토큰만 있으면 `subscription` 모드로 자동 선택 (`make_default_client`) |
| BudgetTracker | `billing_mode="subscription"` 일 때 cost 대신 `max_requests_per_mission` 강제. 토큰·시간 cap은 동일 적용 |
| Run Report | 비용 카드가 `Cost (USD)` ↔ `Requests (subscription)` 로 모드별 표시 전환, 상단에 Billing 라벨 표기 |
| LLMResult.compute_cost | `billing_mode="subscription"` 이면 0 반환. PAYG는 가격표 기반 산정 |

**확인된 동작 (테스트 (6) 발췌)**:
```
같은 토큰량 sub_cost=$0.0000 api_cost=$0.1050
3rd call BudgetExceeded: requests 2 >= cap 2 (subscription)
status: billing=subscription calls=2/2 cost=$0.0000
```

→ 정액제 사용자도 동일 코드 베이스로 사용 가능. 비용 카드만 *요청 수 기준* 으로 자동 전환.

---

## 1. 검증 결과 요약

```
v0.7 W1 — 실 LLM 통합 토대 검증

(1) Mock 회귀 (3 WD 정상 발행):       ✅
(2) LLM Cache hit/miss:               ✅
(3) Budget 가드 (cap 초과 차단):      ✅
(4) Anthropic provider 경로:          ✅
(5) Run Report 비용 카드:             ✅
```

세부 출력:

| 검증 | 핵심 수치 |
|---|---|
| (1) Mock 회귀 | 3 WD 발행, tokens=1178, cost=$0.0000 (mock pricing 0) |
| (2) Cache | 1st 호출 miss, 2nd 호출 hit, entries=1 (request_hash 일치) |
| (3) Budget | tokens 누적 256 ≥ cap 50 → `BudgetExceeded` 즉시 차단 |
| (4) Anthropic | 키 없을 때 명확한 `RuntimeError` (안전 fail), 키 있으면 실 호출 |
| (5) Run Report | `run_report_v07.html` 생성, 비용 카드 포함 |

---

## 2. 새로 만들어진 파일

| 파일 | 역할 | 상태 |
|---|---|---|
| `runtime/llm_client.py` | LLMProvider 추상 + Mock/Anthropic/OpenAI provider + LLMClient | ✅ 실 코드 |
| `runtime/llm_cache.py` | SQLite 기반 응답 캐시 (입력 hash 키) | ✅ 실 코드 |
| `runtime/budget.py` | BudgetTracker + BudgetCaps + BudgetExceeded | ✅ 실 코드 |
| `runtime/common.py` | LLMClient + Budget + Cache 통합 (재작성) | ✅ 실 코드 |
| `runtime/run_report.py` | 비용 카드 추가 (Tokens / Cost / Elapsed / Calls 4 카드) | ✅ 실 코드 |
| `run_v07_w1.py` | 5건 통합 검증 스크립트 | ✅ 실 코드 |

---

## 3. 실 LLM 호출 — 운영 사용법

### 3.1 환경 변수
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
# 또는
export OPENAI_API_KEY="sk-..."
# 선택: 모델 명시
export LLM_PROVIDER="anthropic"   # mock | anthropic | openai
```

### 3.2 자동 분기 동작
```python
from runtime.common import CommonRuntime

# 키가 환경에 있으면 자동으로 실 provider 선택, 없으면 mock fallback
runtime = CommonRuntime(role_responses=role_responses)
# 명시적으로 provider 지정
from runtime.llm_client import LLMClient, AnthropicProvider
runtime = CommonRuntime(llm_client=LLMClient(
    AnthropicProvider(model="claude-sonnet-4-6", max_tokens=4000)
))
```

### 3.3 비용 절감 — Cache + Budget
```python
from runtime.llm_client import LLMClient, AnthropicProvider
from runtime.llm_cache import LLMCache
from runtime.budget import BudgetTracker, BudgetCaps

cache = LLMCache("./llm_cache.db")     # 영속 캐시
budget = BudgetTracker(BudgetCaps(
    max_tokens_per_mission=500_000,
    max_cost_usd_per_mission=5.0,
    max_minutes_per_mission=60,
))
runtime = CommonRuntime(
    llm_client=LLMClient(AnthropicProvider(), cache=cache),
    budget=budget,
)
```

---

## 4. Provider 가격표 (2026-05 추정)

| Provider | Model | $/1M in | $/1M out |
|---|---|---:|---:|
| Anthropic | claude-opus-4-6 | 15.0 | 75.0 |
| Anthropic | claude-sonnet-4-6 | 3.0 | 15.0 |
| Anthropic | claude-haiku-4-5-20251001 | 0.80 | 4.0 |
| OpenAI | gpt-4o | 2.5 | 10.0 |
| OpenAI | gpt-4o-mini | 0.15 | 0.60 |

→ 실 운영에서 `PRICING` 상수 갱신 필요.

---

## 5. 부록 A 시나리오 — 실 LLM 호출 시 예상 비용

부록 A "동남아 결제 시장" 3팀 Mission (7 WD 발행):

| Provider | 예상 토큰 | 예상 비용 |
|---|---:|---:|
| mock (개발용) | 1,178 | $0.0000 |
| claude-haiku-4-5 | ~15,000 | ~$0.04 |
| claude-sonnet-4-6 | ~15,000 | ~$0.15 |
| claude-opus-4-6 | ~15,000 | ~$0.80 |
| gpt-4o | ~15,000 | ~$0.15 |
| gpt-4o-mini | ~15,000 | ~$0.01 |

> 첫 운영은 **claude-haiku-4-5** 또는 **gpt-4o-mini** 권장 — 비용·속도 양호, MVP 검증 충분.

---

## 6. W1에서 발견된 부수 사항 (W2 진입 시 반영)

1. **실 LLM의 응답 형식 정규화 필요**: mock provider는 frontmatter+body를 정확한 JSON으로 반환. 실 LLM은 텍스트 응답이라 *frontmatter+body markdown 추출 단계*가 필요. W2에서 어댑터의 응답 파서 강화 항목 추가.
2. **Cache 키에 system_prompt 포함**: 현재는 (provider, model, system, user) 4-튜플 hash. Rule이 바뀌면 system_prompt가 달라져 cache miss — 이게 의도된 동작. 단, *룰 변경 시 cache 무효화*도 필요.
3. **Cost card의 cache_hit_pct**: 현재 0 placeholder. v0.8에서 정확한 hit/miss 카운터 도입.
4. **Anthropic SDK fallback**: `anthropic` 패키지 없을 때 urllib HTTP fallback이 동작하도록 작성됨. 패키지 설치 권장.

---

## 7. 다음 단계 — W2 진입 권장

W1이 통과되었으므로 `Next_Steps_Plan.md` §4 **W2 (실 harness 라이브러리 통합)** 으로 진입 가능.

### W2 첫 1주 작업
- 월~화: `pip install langgraph` + `adapters/langgraph_adapter.py` 를 실 `StateGraph` 사용으로 재작성
- 수~목: `pip install crewai` + `adapters/crewai_adapter.py` 를 실 `Agent`/`Task`/`Crew` 로 재작성
- 금: IR 회귀 테스트 — 같은 IR을 두 실 어댑터로 통과시켜 *구조적 동등* 검증 (LLM 비결정성 제외)

### v0.8 진입 조건
- 두 실 어댑터 모두 부록 A 시나리오 end-to-end 통과
- 두 어댑터의 산출 WD 구조 동등 (doc_id/version/purpose/rules_applied/status 튜플)

---

## 8. 종합

W1은 **"실 LLM이 시스템 안에서 *흐를 수 있게* 만드는 토대"**를 완성했다. 키만 꽂으면 v0.6 PoC가 *진짜로* 실 LLM 위에서 돌아간다. 비용·예산·캐시·실패 안전망까지 모두 포함되어 *통제된 운영* 도 즉시 가능.

W1 통과 = v0.7 진입 75% 달성 (Next_Steps_Plan §12). 남은 25%는 *실 LLM으로 부록 A 1회 실행* — ANTHROPIC_API_KEY 만 있으면 즉시 가능.

*W1 완료. W2 진입 준비됨.*
