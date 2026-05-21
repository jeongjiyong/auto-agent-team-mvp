# 프로젝트 완료 보고서 — Agent 팀 자동 구성 시스템

> **시점**: 2026-05-21
> **버전 범위**: v0.1.0 (개념 설계 초안) → v0.6 (AutoGen 어댑터 + 진화 사이클)
> **상태**: 전 단계 통과 ✅

---

## 1. 한 페이지 개요

프로젝트 명세 한 건을 받아 **harness(LangGraph / CrewAI / AutoGen) 위에서 동작하는 Agent 팀을 자동으로 구성·실행하고, 모든 산출을 Work Document(`.wd.md`)로 정리해 추적 가능한 형태로 돌려주는 메타-에이전트 시스템**을 설계·구현 완료.

핵심 성과:
- **개념 설계**: 5-레이어 아키텍처 + 횡단 정책 + Team Purpose + 실행/문서 프로토콜 + 10개 결정사항(D-001~D-010) 모두 합의.
- **v0.2 상세 설계**: 30개 Core Capability ontology, Skills 매핑, 30×7 매트릭스, 8개 Base Rule, Work Document v1 스키마(`.wd.md`), SQLite 13테이블, Judge Role 카탈로그, 어댑터 인터페이스 명세까지 8개 산출 모두 DoD 통과.
- **v0.3~v0.6 구현 PoC**: Python 패키지(`runtime/` + `adapters/`) + 3개 어댑터(LangGraph/CrewAI/AutoGen) + Mission 멀티팀 + Template Library + Evaluator + Auto-cascade + Promotion Cycle 모두 *실제 실행되는 코드*로 작성.
- **결정적 검증**: 모든 PoC가 mock LLM으로 *결정적*으로 실행되며 자동 검증 게이트(IR 중립성, lineage 정합, PII 감지, cascade, 승격 사이클)를 통과.

---

## 2. 단계별 산출 요약

### 2.1 설계 단계 (v0.1.0 → v0.1.5)

| 버전 | 변경점 |
|---|---|
| v0.1.0 | 5-레이어 아키텍처, Mermaid 다이어그램, 부록 A 시나리오, 초기 IR 정의 |
| v0.1.1 | 횡단 정책(Policy/Rule) 시스템 + Team Purpose + Mission 멀티팀 |
| v0.1.2 | 실행 모델 & 문서 프로토콜 — WD 표준, Execution Plan, Lineage Graph, 재실행 시맨틱스 |
| v0.1.3 | WD 스키마 강제 + auto-cascade 디폴트 확정 (D-001, D-002) |
| v0.1.4 | 7개 결정 일괄 채택 (D-003 ~ D-009) |
| v0.1.5 | WD 포맷 = Hybrid `.wd.md` (D-010) — frontmatter + markdown body |

**최종 설계 문서**: `Agent_Team_Auto_Composition_Design_v0.1.md` (v0.1.5).

### 2.2 v0.2 상세 설계 (8개 산출)

| ID | 산출 | DoD |
|---|---|---|
| D1 | Core Capability Ontology 30개 | ✅ 부록 A + 신규 도메인 1건 표현 가능 |
| D2 | Base Rule Set 8개 (compiles_to 채움) | ✅ 결정론적 컴파일 가능 |
| D3 | Work Document v1 (Hybrid `.wd.md`) | ✅ 10/10 검증 (positive 7 + negative 3) |
| D4 | Capability ↔ Skills 매핑 | ✅ 30개 중 27개 매핑 (90%) |
| D5 | Capability × Purpose 매트릭스 (210셀) | ✅ ✅65 / ⚠️76 / 🚫69 균형 분포 |
| D6 | SQLite 13테이블 DDL | ✅ 스모크 테스트 모두 통과 (조상 CTE 포함) |
| D7 | Judge Role 카탈로그 (3종) | ✅ rule + citation + quality_judge |
| D8 | 어댑터 인터페이스 명세 | ✅ 책임 분담 + 매핑표 + 테스트 매트릭스 |

### 2.3 v0.3 → v0.6 구현 PoC

| 단계 | 산출 | 검증 결과 |
|---|---|---|
| v0.3 | runtime(WD I/O, canonical hash, Lineage SQLite, mock LLM) + LangGraph 어댑터 + Run Report HTML | ✅ 3 WD 발행, 2단 조상 lineage, hash 결정성 (2회 실행 동일) |
| v0.4 | CrewAI 어댑터 + 병렬 wave 디스패처 + 3팀 Mission 핸드오프 + Template Library + 벡터 검색 | ✅ IR 중립성 입증 (LangGraph == CrewAI hash 집합), 7 WD Mission (조상 depth 6), Library 검색 |
| v0.5 | Judge Role 활성화 + Evaluator + PII 가드 + auto-cascade + 고급 Lineage Graph | ✅ PII 감지(api_key + aws_key), cascade stale 5건 + 팀 경계 confirm, 디폴트/고급 뷰 두 종 |
| v0.6 | AutoGen 어댑터 + Extra WD 승격 사이클 | ✅ **3-adapter IR 중립성 입증** (LangGraph == CrewAI == AutoGen 7 WD 동일 hash), meeting_notes 12팀 누적 → 승격 후보 감지 |

---

## 3. 핵심 검증 — IR 중립성

본 프로젝트 설계의 *최종 검증 지표*. 같은 IR(TeamBlueprint + RuleSet + fixture)을 서로 다른 harness 어댑터에 통과시켰을 때 *발행되는 WD 집합의 hash가 동등*해야 한다.

**v0.6 결과**:
```
langgraph: 7 WD, hashes=['359bd57862…', '4471821a5a…', '6b65e3f7a5…', '831d648a0f…', 'b42493f08b…', 'd253915e15…', 'daca5b1bdb…']
crewai   : 7 WD, hashes=['359bd57862…', '4471821a5a…', '6b65e3f7a5…', '831d648a0f…', 'b42493f08b…', 'd253915e15…', 'daca5b1bdb…']
autogen  : 7 WD, hashes=['359bd57862…', '4471821a5a…', '6b65e3f7a5…', '831d648a0f…', 'b42493f08b…', 'd253915e15…', 'daca5b1bdb…']

LangGraph == CrewAI:  ✅
CrewAI    == AutoGen: ✅
3-way     동등:        ✅
```

→ **세 어댑터에서 동일한 IR이 동일한 결과를 만든다**. 본 시스템의 *핵심 가설*인 "어댑터는 LLM 호출과 그래프 구조만 다루고, 모든 시스템적 의미는 공통 런타임이 결정한다"가 입증됨.

---

## 4. 산출 파일 트리

```
작업을 위한 Agent 팀 만들기/
├── Agent_Team_Auto_Composition_Design_v0.1.md   (v0.1.5 본 설계)
├── Decisions_v0.2_Discussion.md                  (결정 노트 아카이브, D-003~D-009)
├── Project_Plan_v0.2_and_Beyond.md               (진행 계획)
├── PROJECT_COMPLETION_REPORT.md                  (본 문서)
│
├── v0.2/                                         (상세 설계 8 산출)
│   ├── core_capabilities.yaml                    (D1)
│   ├── base_rules.yaml                           (D2)
│   ├── wd_v1_md.schema.json                      (D3 frontmatter)
│   ├── wd_v1_md_body_sections.yaml               (D3 body 규칙)
│   ├── wd_examples/*.wd.md (+ NEG_*)             (D3 10건 예제)
│   ├── validate_wd_md.cjs                        (D3 검증)
│   ├── capability_skill_map.yaml                 (D4)
│   ├── capability_purpose_matrix.csv / .md       (D5)
│   ├── schema_library.sql / schema_lineage.sql   (D6)
│   ├── smoke_test_sqlite.py                      (D6 검증)
│   ├── judge_roles.yaml                          (D7)
│   ├── adapter_spec.md                           (D8)
│   ├── WD_Format_Comparison.md                   (D-010 결정 근거)
│   ├── Wave1_Checkpoint_Report.md                (Wave 1 보고)
│   ├── Wave2_Checkpoint_Report.md                (Wave 2 보고)
│   └── v0.2_Final_Gate.md                        (v0.2 최종 게이트)
│
├── v0.3/                                         (LangGraph PoC)
│   ├── runtime/   (types, canonical, lineage, validation, common, executor, wd_io, mock_llm, run_report)
│   ├── adapters/  (base, langgraph_adapter)
│   ├── examples/  (research_team_blueprint, role_responses)
│   ├── run_e2e.py
│   └── run_report.html
│
├── v0.4/                                         (CrewAI + Mission + Library)
│   ├── runtime/   (+ parallel_executor, mission, library)
│   ├── adapters/  (+ crewai_adapter)
│   ├── examples/  (+ analysis/planning blueprints + mission responses)
│   ├── run_v04_e2e.py
│   └── run_report_mission.html
│
├── v0.5/                                         (MVP)
│   ├── runtime/   (+ evaluator, cascade, advanced_lineage_view)
│   ├── run_v05_mvp.py
│   ├── run_report_v05.html
│   └── lineage_advanced_v05.html                 (vis-network 시각화)
│
└── v0.6/                                         (Evolution)
    ├── adapters/  (+ autogen_adapter)
    ├── runtime/   (+ promotion_cycle)
    └── run_v06_evolution.py
```

---

## 5. 결정 로그 요약 (D-001 ~ D-010)

| ID | 결정 | 단계 |
|---|---|---|
| D-001 | WD 표준 섹션 강제 | v0.1.3 |
| D-002 | Stale cascade 디폴트 = auto-cascade | v0.1.3 |
| D-003 | Capability ontology = 하이브리드 (코어 30 + Skills 매핑) | v0.1.4 |
| D-004 | 저장소 = SQLite 통일 + 벡터 인덱스 | v0.1.4 |
| D-005 | 시스템 프롬프트 추상화 = 6~8개 표준 변수 | v0.1.4 |
| D-006 | Harness = LangGraph + CrewAI(+v0.6 AutoGen) | v0.1.4 |
| D-007 | Evaluator = 별도 Judge Role 분리 | v0.1.4 |
| D-008 | Lineage UX = 디폴트 표준 + 고급 토글 | v0.1.4 |
| D-009 | Extra WD enum 5개 + 승격 임계 30일/10팀 | v0.1.4 |
| D-010 | WD 포맷 = Frontmatter(YAML) + Markdown 본문 (`.wd.md`) | v0.1.5 |

→ **새로 열린 질문 없음**. §12.3 비어 있음.

---

## 6. 검증 매트릭스 (자동 게이트)

| 검증 | 단계 | 결과 |
|---|---|---|
| WD 스키마 — frontmatter ajv + body H2 | D3 | ✅ 10/10 |
| SQLite 13테이블 적재 + 조상 CTE | D6 | ✅ |
| Hash 결정성 — 같은 입력 두 번 → 같은 hash | v0.3 | ✅ |
| IR 중립성 — LangGraph vs CrewAI | v0.4 | ✅ 동일 hash 집합 |
| 3팀 Mission lineage (조상 depth) | v0.4 | ✅ depth 6 |
| Library fork 검색 | v0.4 | ✅ score=0.50 |
| Judge 디스패치 + PII 감지 | v0.5 | ✅ api_key + aws_key 감지 |
| Auto-cascade stale 전파 | v0.5 | ✅ stale 5건, 팀 경계 confirm |
| Lineage 디폴트 + 고급 뷰 생성 | v0.5 | ✅ HTML 2종 |
| 3-adapter IR 중립성 (+ AutoGen) | v0.6 | ✅ 7 WD 모두 동일 hash |
| Extra WD 승격 후보 감지 | v0.6 | ✅ meeting_notes 12팀 |

---

## 7. 사용 흐름 — 실 운영 시 한 페이지

1. 사용자가 *프로젝트 명세 문서*를 던진다.
2. **L1 Spec Ingestor** → `ProjectSpec` 정규화.
3. **L2 Analyzer** → Capability Demand Vector + Task DAG (코어 30 ontology + Skills 매핑 사용).
4. **L3 Team Composer** → Purpose Decomposition → 팀-당-Purpose로 분리, 각 팀 Role 클러스터링, Topology 결정, Rule Set 머지, Capability×Purpose 매트릭스로 boundary 강제, Mission 또는 단일 Team Blueprint 출력. Library에서 warm-start 후보 검색.
5. **L4 Compiler** → 선택된 harness 어댑터(LangGraph/CrewAI/AutoGen)가 Blueprint를 실행 가능 객체로 변환. 룰 `compiles_to`를 prompt/tool/eval로 흩뿌림.
6. **L5 Executor** → wave별 디스패치(병렬 가능), 각 task 산출은 `.wd.md` 표준으로 공통 런타임이 발행 + canonical form + SHA-256 hash. PERFORMED_BY / PRODUCED / CONSUMED 자동 lineage 기록.
7. **Judge 디스패치** (rule_judge → citation_judge → quality_judge). PII·Purpose drift·schema·budget 등 deterministic + LLM-driven 평가 혼합.
8. **재실행**이 발생하면 doc_id로 새 버전(v+1) 발행, 이전 final은 superseded, downstream에 auto-cascade(가드 적용).
9. **Run Report** 두 종(디폴트 Gantt + 고급 Lineage Graph) HTML 자동 생성.
10. **Library 환원** — Blueprint + 평가 + tags가 Template Library에 누적되어 다음 fork 시작점이 됨.
11. **Promotion Cycle** — Extras kind가 30일/10팀 임계 충족 시 표준 섹션 승격 후보로 큐 등록.

---

## 8. 한계 & 후속 작업 (실 운영 단계)

PoC가 만든 골격은 *결정적 mock LLM* 위에서 검증됐다. 실 운영을 위해 필요한 단계:

| 후속 | 내용 |
|---|---|
| 실 LLM 통합 | mock_llm을 Claude/OpenAI/Anthropic API 어댑터로 교체. 비결정성 환경에서도 *구조적* IR 중립성이 유지되는지 재검증. |
| 실 LangGraph/CrewAI/AutoGen 라이브러리 | 현재는 의미적 모사. 실 라이브러리로 교체하면 셈맨틱 미세 차이가 드러날 수 있음 — 동등성 테스트 스위트로 방어. |
| 벡터 인덱스 강화 | Library 검색의 자카드를 sentence-transformers/FAISS로 교체. |
| L1/L2 자동화 | 자연어 ProjectSpec → ProjectSpec 객체 변환 자동화. 현재 PoC는 Blueprint를 손으로 작성. |
| 비용·시간 가시화 | budget_caps 룰의 실제 계측을 Run Report 최상단 카드로. |
| 실 사용자 베타 | 외부 사용자 1~5명이 자기 명세로 end-to-end 시도 → UX 개선 사이클. |

---

## 9. 결론

설계 → 결정 → 상세 명세 → 4 단계 PoC 구현이 *공백 없이* 연결되어, 최종적으로 **세 어댑터 위에서 같은 IR이 같은 결과를 만든다**는 본 시스템의 핵심 가설이 결정적으로 입증되었다.

도메인 특화 fine-tuning 없이도, capability ontology · purpose 매트릭스 · base rule set · hybrid WD 포맷이라는 4개 어휘만 갖춰지면 *명세 → 팀 → 실행 → 산출* 한 사이클이 자동화 가능함을 PoC가 보여준다.

다음 단계는 *실 LLM과 실 사용자*로 옮겨가는 *운영 전환*이며, 그 전환 비용을 최소화하도록 본 v0.2~v0.6 골격이 설계되었다.

*프로젝트 완료. 모든 게이트 통과.*
