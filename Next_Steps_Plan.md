# 다음 단계 계획 — v0.6 PoC → v1.0 운영 가능 시스템

> **시점**: 2026-05-21
> **출발 상태**: PoC 데모 골격 완성 (`HANDOFF.md` 참조)
> **목표 상태**: **외부 사용자가 자기 명세를 던져 실 LLM 위에서 end-to-end 실행 가능, 결과 신뢰 가능한 시스템**
> **버전 경로**: v0.7 → v0.8 → v0.9 → **v1.0**

---

## 1. v1.0 진입 조건 (Definition of Done)

다음 5가지가 *모두* 충족되어야 v1.0:

1. 자연어 명세 1건 → 시스템이 자동으로 팀 구성·실행·산출 (사람 손이 *어디서도 필수가 아닌* 상태)
2. 실 LLM(Claude/OpenAI)로 실행 시, 같은 명세를 두 번 돌렸을 때 *구조적* 결과 동등 (WD 종류·rules_applied·lineage 모양 동일)
3. 실 LangGraph + 실 CrewAI 두 어댑터로 같은 명세를 돌렸을 때 *구조적* 결과 동등 (LLM 비결정성 제외)
4. 외부 사용자 ≥3명이 *자기 명세*로 end-to-end를 1회 이상 성공 (사용 후 NPS·이슈 수집)
5. 운영 비용 가시화 (토큰·시간·비용 카드가 Run Report 최상단)

---

## 2. 큰 그림 — 5개 워크스트림 + 4 마일스톤

```
W1. 실 LLM 통합           ──┐
                            ├──► v0.7  (실 LLM, mock harness)
W3. 벡터 인덱스 강화      ──┘

W2. 실 harness 통합       ─────► v0.8  (실 LLM + 실 harness)

W4. L1/L2 자동화          ─────► v0.9  (명세 자동 분해)

W5. 외부 사용자 베타      ─────► v1.0  (운영 가능)
```

| 단계 | 진입 조건 | 핵심 산출 | 종료 조건 (DoD) |
|---|---|---|---|
| **v0.7** | v0.6 모두 통과 ✅ | LLM 어댑터(Claude/OpenAI), 벡터 인덱스(FAISS/sentence-transformers) | 부록 A 시나리오를 실 LLM으로 1회 성공, *구조적* 결정성 유지 |
| **v0.8** | v0.7 안정 | 실 LangGraph + 실 CrewAI 통합, 회귀 테스트 매트릭스 | 같은 명세를 두 실 어댑터에서 *구조적* 동등 산출 |
| **v0.9** | v0.8 안정 | L1 Spec Ingestor + L2 Analyzer 자동화 | 자연어 명세 1건이 *손 보정 없이* Blueprint로 분해됨 |
| **v1.0** | v0.9 안정 | 베타 운영, 비용·모니터링 가시화 | 외부 사용자 ≥3명, end-to-end 성공률 ≥80% |

---

## 3. W1 — 실 LLM 통합 (v0.7 핵심)

### 3.1 작업 분해

| ID | 내용 | 산출 |
|---|---|---|
| W1-T1 | `runtime/llm_client.py` — Claude/OpenAI 공통 인터페이스 (provider 추상) | 새 파일 |
| W1-T2 | `runtime/mock_llm.py` 를 `LLMClient` 의 *Mock provider*로 재편 (테스트용 유지) | 갱신 |
| W1-T3 | `CommonRuntime.llm_call()` 가 provider config(env, key, model id)로 분기 | 갱신 |
| W1-T4 | 토큰 카운트·비용·지연 추적이 실 응답에 결합되도록 LLMResult 확장 | types 갱신 |
| W1-T5 | 결정성 부분 보존 — *모델 응답 캐싱 레이어* (입력 hash → 캐시 응답) | 새 파일 `runtime/llm_cache.py` |
| W1-T6 | 비용 가시화 — Run Report에 *토큰/비용/지연* 카드 추가 | run_report.py 갱신 |
| W1-T7 | 안전망 — `base.bounded_runtime` 룰의 실 budget enforcement (cap 초과 시 중단) | common.py 가드 추가 |
| W1-T8 | E2E 테스트 — 부록 A 시나리오를 실 Claude로 1회, mock으로 1회 → *구조* 비교 | 새 테스트 |

### 3.2 DoD
- 부록 A "동남아 결제 시장" 3-팀 Mission이 실 Claude API로 end-to-end 성공
- 산출 7개 WD의 *frontmatter 구조*(producer/inputs/consumers/rules_applied)가 mock 실행과 동일
- 비용 카드: 총 토큰·총 시간·총 USD 정확히 표시

### 3.3 위험
- **API 키 관리**: `.env` + dotenv. Git 절대 금지.
- **속도/비용 폭발**: budget cap을 *항상 on*. cap 초과 시 즉시 중단 + 사용자 확인.
- **응답 형식 불일치**: 실 LLM이 fixture만큼 깔끔한 frontmatter+body를 안 줄 수 있음 → 응답 정규화 단계 추가 (W1-T9 후속).

### 3.4 규모: **L** (2~3주)

---

## 4. W2 — 실 harness 라이브러리 통합 (v0.8 핵심)

### 4.1 작업 분해

| ID | 내용 |
|---|---|
| W2-T1 | `pip install langgraph` 후 `adapters/langgraph_adapter.py` 를 실 `StateGraph` 사용으로 재작성 |
| W2-T2 | `pip install crewai` 후 `adapters/crewai_adapter.py` 를 실 `Agent`/`Task`/`Crew` 로 재작성 |
| W2-T3 | (선택) AutoGen 통합 — v1.0까지는 *후순위*, 우선 두 어댑터 안정화 |
| W2-T4 | `runtime/llm_client.py` 를 두 harness 안에서 *공통 LLM provider* 로 사용 (양쪽 어댑터 동일 응답) |
| W2-T5 | publish_wd 위치 검증 — LangGraph는 노드 종료 callback, CrewAI는 Task callback에서 호출되는지 |
| W2-T6 | 도구 바인딩 — ToolBinding → langchain `Tool` 또는 CrewAI tool 형식 변환 |
| W2-T7 | IR 회귀 테스트 매트릭스 — 같은 IR을 두 실 어댑터에 통과시켜 *구조적 동등* 검증 (LLM 비결정성으로 hash는 다를 수 있음 → *구조 동등*이 새 지표) |
| W2-T8 | 비용 비교 — 같은 명세에서 두 어댑터의 토큰/시간 차이 보고 |

### 4.2 IR 중립성 지표 갱신
v0.6의 *hash 동등성* → v0.8의 *구조 동등성*:
- 발행된 WD set의 `(doc_id, version, purpose, rules_applied, status)` 튜플이 동등
- Lineage Graph의 노드·엣지 모양 동등
- hash 자체는 LLM 비결정성으로 차이 — 자연스러움

### 4.3 DoD
- 같은 Blueprint를 LangGraph와 CrewAI로 각각 실행 → WD set 구조 동등
- 두 어댑터의 토큰 비용 차이 보고서 (어느 게 더 비싼지)

### 4.4 위험
- **LangGraph vs CrewAI 셈맨틱 차이**: hierarchical topology의 manager agent 의미 다름. *어댑터 매핑 테이블* 갱신 필요.
- **도구 호환성**: skill ↔ langchain tool ↔ CrewAI tool 변환 손실.

### 4.5 규모: **L** (3~4주)

---

## 5. W3 — 벡터 인덱스 강화 (v0.7 보조)

### 5.1 작업 분해

| ID | 내용 |
|---|---|
| W3-T1 | `library.py` 에 sentence-transformers 임베딩 추가 (모델: `BAAI/bge-small-en-v1.5` 또는 한국어 `BAAI/bge-m3`) |
| W3-T2 | `team_template` 등록 시 자동 임베딩 → FAISS 인덱스에 추가 |
| W3-T3 | `library.search()` 를 (purpose 필터 + 임베딩 cosine top-K + 태그 자카드 boost) 로 변경 |
| W3-T4 | 임베딩 캐싱 — content_hash 기반 |
| W3-T5 | 회귀 테스트 — 부록 A의 "동남아 결제 시장 리포트" 템플릿을 등록 후 "라틴아메리카 결제 시장" 명세로 검색 → top-1 매칭 |

### 5.2 DoD
- 도메인 다른 명세에서도 *purpose가 같으면* 적절한 fork 후보가 top-3에 들어옴

### 5.3 규모: **M** (1~2주)

---

## 6. W4 — L1/L2 자동화 (v0.9 핵심)

### 6.1 작업 분해

| ID | 내용 |
|---|---|
| W4-T1 | `runtime/l1_spec_ingestor.py` — 자연어 문서(.md/.docx) → `ProjectSpec` 정규화 |
| W4-T2 | `runtime/l2_analyzer.py` — `ProjectSpec` → Capability Demand Vector + Task DAG |
| W4-T3 | L2는 LLM 사용 — 다만 *closed set capability ontology* 안에서만 답하도록 강제 (환각 방지) |
| W4-T4 | `runtime/l3_composer.py` — Capability Vector + Purpose 매트릭스 → Mission/Team Blueprint 자동 생성 |
| W4-T5 | L3는 Library warm-start 먼저 → 적합 fork 없으면 새로 작성 |
| W4-T6 | 사용자에 *질문 큐* 인터페이스 — L2가 모호한 부분을 식별하면 사용자에게 되묻는 UI |
| W4-T7 | E2E — 자연어 명세 한 페이지 → 자동 Blueprint → 실행 → 결과 |

### 6.2 DoD
- 부록 A 명세를 *자연어 한 페이지로* 던지면 자동으로 3-팀 Mission Blueprint가 생성됨
- 사람이 손댄 부분(질문 응답 외) 없음

### 6.3 위험
- **L2 환각**: capability ontology 밖 단어를 만들어낼 위험 → strict mode (closed set만 채택, 외 단어는 후보 큐)
- **Purpose 식별 오류**: "분석 후 기획"이 single purpose=planning으로 압축될 수 있음 → 명시적 decompose 프롬프트

### 6.4 규모: **L+** (4주+)

---

## 7. W5 — 외부 사용자 베타 (v1.0)

### 7.1 작업 분해

| ID | 내용 |
|---|---|
| W5-T1 | 사용자 모집 — 3~5명 (도메인 다양화: 시장 리서치 1, 기술 문서 1, 정책 분석 1) |
| W5-T2 | 베타 가이드 작성 — 1시간 안에 자기 명세 던질 수 있는 워크플로우 |
| W5-T3 | 인스턴스 격리 — 베타 사용자마다 별도 SQLite + Library 디렉토리 |
| W5-T4 | 피드백 채널 — Run Report에 *피드백 위젯* 삽입 |
| W5-T5 | 운영 모니터링 — 토큰·실패·재실행률 일일 대시보드 |
| W5-T6 | 후처리 — 1주 운영 후 *공통 실패 패턴* 정리 → ontology/rule 보강 |

### 7.2 DoD
- 베타 사용자 ≥3명, end-to-end 성공률 ≥80%
- 사용자 NPS ≥7/10 (소수 정량 + 정성 피드백)
- 운영 1주 동안 critical bug 0건

### 7.3 규모: **M~L** (2~4주, 모집·운영·후처리)

---

## 8. 의존성과 권장 순서

```
W1 ────► v0.7 ────► W2 ────► v0.8 ────► W4 ────► v0.9 ────► W5 ────► v1.0
                              ▲
                              │
W3 (병렬 가능) ──────────────┘
```

**권장 순서**:
1. **W1 (실 LLM)** — 가장 큰 변환점. 이거 안 되면 다른 거 다 의미 약함.
2. **W3 (벡터 인덱스)** — W1과 병렬 진행 가능 (서로 독립).
3. **W2 (실 harness)** — W1 통과 후. 실 LLM에서 두 harness가 일관 동작하는지 검증.
4. **W4 (L1/L2 자동화)** — W2 안정 후. 자동화의 출력이 결국 어댑터를 통해 LLM·harness에 닿기 때문.
5. **W5 (베타)** — W4 안정 후. 자동화 없으면 베타 사용자가 Blueprint를 직접 짜는 일이 생김.

---

## 9. 마일스톤 게이트 & 체크포인트

각 버전 종료 시 다음을 *반드시* 점검:

| 게이트 | 점검 항목 |
|---|---|
| v0.7 게이트 | 실 LLM 1회 성공, 비용 카드 표시, mock과 *구조* 동등 |
| v0.8 게이트 | 실 LangGraph + 실 CrewAI 두 어댑터 *구조* 동등, 토큰 비교 보고 |
| v0.9 게이트 | 자연어 명세 → Blueprint 자동, 사람 손 *질문 응답 외* 없음 |
| v1.0 게이트 | 외부 사용자 ≥3명, end-to-end 성공률 ≥80%, NPS ≥7, critical bug 0 |

각 게이트 실패 시: 그 버전을 *보완 모드*로 1주 더, 다음 버전 진입 보류.

---

## 10. 리스크 종합

| 리스크 | 영향 | 완화 |
|---|---|---|
| 실 LLM의 응답 형식 깨짐 | W1 막힘 | 응답 정규화 단계 + 재시도 정책 + Strict JSON mode |
| 토큰 비용 폭발 | 전체 진척 | budget cap *항상 on*, cap 초과 즉시 중단, 사용자 confirm 후 진행 |
| 두 harness의 셈맨틱 미세 차이 | W2 lineage 어긋남 | 어댑터별 매핑 테이블 + 회귀 테스트 매트릭스, 차이가 *해석 가능*하면 OK |
| L2 환각 (capability 만들어냄) | W4 자동화 신뢰 무너짐 | Closed set 강제, 외 단어는 후보 큐로 격리 + 사용자 승인 |
| 베타 사용자 모집 실패 | W5 지연 | 내부 동료부터 시작, 외부는 점진적 |
| Skill marketplace 변동 | D4 매핑 만료 | `last_verified` 정기 재검증 (월 1회) |
| 외부 도메인이 ontology 안 맞음 | 적용 가능성 제한 | 베타에서 발견된 빈 자리를 ontology +N 확장 (D9 승격 사이클 활용) |

---

## 11. 비용·시간 거친 추정 (참고)

| 단계 | 인력 | 기간 | LLM 비용 (월) |
|---|---|---|---|
| v0.7 | 1~2명 | 2~3주 | $50~200 (개발 테스트) |
| v0.8 | 1~2명 | 3~4주 | $100~400 |
| v0.9 | 1~2명 | 4주+ | $200~800 |
| v1.0 베타 | 2~3명 | 2~4주 | $500~2000 (사용자 트래픽 포함) |
| **합계** | | **11~15주** | **$850~3400 누적** |

> 추정은 *밀도 있는* 개발 가정. 더 가벼운 페이스라면 2배 시간 + 비용은 비슷 (사용량은 늘지 않음).

---

## 12. 즉시 착수 권장 — 가장 영향 큰 한 가지

> **W1-T1 + W1-T3 부터 — `runtime/llm_client.py` 추가 + `CommonRuntime.llm_call()` 분기**

*왜*: 이게 풀리면 *다른 모든 검증이 진짜가 된다*. 데이터 모델·검증·Lineage·Run Report 다 이미 있어서, LLM 한 곳만 실제로 바꾸면 즉시 시스템 *전체*가 살아난다. 가장 ROI 큰 한 발.

**구체 첫 1주 작업**:
- 월: `runtime/llm_client.py` 추상 + Anthropic provider 구현
- 화: dotenv 셋업 + API 키 관리 + 재시도/타임아웃
- 수: `llm_cache.py` (입력 hash → 응답 캐싱, 개발 비용 절감)
- 목: `CommonRuntime.llm_call()` 통합 + 부록 A 1팀(research) 실 실행
- 금: Run Report 비용 카드 추가, 비용 가시화

이 1주가 통과하면 v0.7로 75% 진입한 셈.

---

## 13. 끝맺음

PoC 단계에서 가장 어려운 *시스템 의미의 정합*은 v0.6까지 결정적으로 검증되었다. 남은 일은 *실 도구로 옮기는 것*이지 *재설계*가 아니다.

이 계획대로 진행하면 ~3개월 내 외부 사용자가 자기 명세로 실 LLM 위에서 시스템을 돌릴 수 있는 상태에 도달한다. 막히는 곳이 있으면 v0.6 골격을 *역으로 추적*하면 어디가 어긋났는지 빠르게 찾을 수 있도록 lineage·결정성 도구가 이미 깔려 있다.

*다음 단계 계획 끝. W1부터 시작하길.*
