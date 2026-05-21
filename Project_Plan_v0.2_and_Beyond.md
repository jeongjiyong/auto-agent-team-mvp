# 진행 계획 — v0.2 → v0.6

> **목적**: v0.1.4(개념 설계 완료) 이후 무엇을, 어떤 순서로, 어떻게 검증하면서 만들지를 정리한 실행 계획.
>
> **연관 문서**:
> - `Agent_Team_Auto_Composition_Design_v0.1.md` (v0.1.4 본 설계)
> - `Decisions_v0.2_Discussion.md` (D-003 ~ D-009 결정 근거 아카이브)
>
> **작성일**: 2026-05-21
> **상태**: Draft — 사용자 합의 후 착수

---

## 0. 현재 상태 한 줄 요약

- v0.1.4: 구조·용어·계약·실행 시맨틱스·9개 결정 모두 합의 완료. 본문 규모는 한 문서 안에서 자기충족적으로 닫혀 있다.
- 다음 단계는 **v0.2 상세 설계**. 본 설계의 *추상*을 *실행 가능한 인터페이스와 데이터*로 굳히는 단계다. 코드를 쓰는 단계는 v0.3부터.

---

## 1. 큰 그림 (v0.2 ~ v0.6)

| 단계 | 한 줄 정의 | 핵심 산출 | 진입 조건 | 종료 조건 (DoD) |
|---|---|---|---|---|
| **v0.2** | 상세 설계 — 추상을 데이터·인터페이스로 굳힌다 | Core Capability 30, Skills 매핑, Cap×Purpose 매트릭스, Base Rule Set 완성본, WD JSON Schema, SQLite 13테이블 DDL, Judge Role 카탈로그, 어댑터 인터페이스 명세 | v0.1.4 합의됨 ✅ | 모든 산출이 *예제 1건씩*과 함께 통과하는 정적 검증 |
| **v0.3** | LangGraph 어댑터 PoC — end-to-end 단방향 흐름 | LangGraph 어댑터, 단일 Purpose 팀 1개 실행, WD 발행/저장, Lineage 기록, 기본 Run Report | v0.2 완료 | 예제 명세 1건 → WD set + Lineage + Gantt 뷰가 자동 생성 |
| **v0.4** | CrewAI 어댑터 + 멀티팀 + 재사용 | CrewAI 어댑터, Template Library + 벡터 검색, Mission 핸드오프, 병렬 wave 디스패처 | v0.3 LangGraph 흐름 안정 | 멀티팀 명세 → Mission 자동 구성·실행, Library에서 fork 1회 성공 |
| **v0.5** | MVP — 평가·가드·재실행·UX | Judge Role 기반 Evaluator, 룰/Purpose drift 가드, auto-cascade 재실행, 고급 Lineage 뷰 | v0.4 다중 팀 흐름 안정 | 외부 사용자 1명이 자기 명세로 end-to-end 돌려 결과 확인 가능 |
| **v0.6** | 다중 추상 검증 & 진화 | AutoGen 어댑터, 그래프 DB 도입 재검토, Extra WD → 표준 섹션 승격 사이클 첫 가동 | v0.5 MVP 사용 데이터 누적 | IR이 3번째 harness를 큰 수술 없이 흡수 |

---

## 2. v0.2 작업 구성 — 3 Wave

v0.2 산출 8건은 의존성에 따라 3개 wave로 묶어 진행한다.

```
Wave 1 (병렬)           Wave 2 (병렬)              Wave 3
─────────────           ─────────────              ──────
Core Capability 30 ─┬─→ Cap × Skills 매핑      ┐
                    ├─→ Cap × Purpose 매트릭스 ┼─→ 어댑터 인터페이스 명세
Base Rule Set 완성본┘                          │      (LangGraph + CrewAI)
WD v1 JSON Schema ──┬─→ SQLite 13테이블 DDL    │
                    └─→ Judge Role 카탈로그    ┘
```

### Wave 1 — Foundations (병렬 3건)
가장 안쪽 의존, 다른 산출의 입력이 된다.

#### v0.2-D1. Core Capability Ontology (30개)
- **목적**: §4.2의 Capability Demand Vector가 다룰 closed set 어휘.
- **방식**: §8.2 Purpose 7개를 가로축에 두고, 각 Purpose에서 *최소 한 번 이상 호출됨직한* capability를 30개 선별. 입자도(粒度) 기준: "한 Role이 자기 책임의 일부로 들고 다닐 단위".
- **산출**: `core_capabilities.yaml` — 각 항목 `{id, label, definition, examples, typical_tools}`.
- **DoD**: 부록 A 시나리오와 새로운 도메인 시나리오 1건(예: "사내 채용 채널 분석")이 모두 30개 안에서 표현 가능. 표현 불가 시 *그 빈 자리를 정확히 명시*하고 30개를 조정.
- **규모**: M.

#### v0.2-D2. Base Rule Set 완성본
- **목적**: §7.5 초안 8개 룰을 `compiles_to` 까지 모두 채운 *실행 가능한* 형태로 굳힌다.
- **산출**: `base_rules.yaml` — 각 룰 `{id, kind, enforcement, statement, compiles_to{prompt_snippet, tool_constraints, eval_check}}`.
- **DoD**: 8개 룰 각각이 (1) 시스템 프롬프트 문장, (2) 도구 제약, (3) Evaluator 체크 중 하나 이상에 결정론적으로 컴파일된다.
- **규모**: S~M.

#### v0.2-D3. Work Document v1 JSON Schema
- **목적**: §10.2 WD 스키마를 *JSON Schema*로 확정. Purpose별 필수 섹션은 conditional schema(`oneOf`/`if-then`)로 표현.
- **산출**: `wd_v1.schema.json` + `wd_examples/` (각 Purpose별 minimal 예시 7건).
- **DoD**: ajv 등으로 7개 예제 모두 검증 통과. *섹션 누락 / 이름 오타 / Extras에 rationale 없음* 의 음성 케이스 3건이 검증 실패로 잡힌다.
- **규모**: M.

### Wave 2 — Derived artifacts (병렬 4건)
Wave 1에 의존.

#### v0.2-D4. Capability ↔ Claude Skills 매핑
- **선행**: D1.
- **목적**: 30개 코어 capability 각각에 대해, 현재 Claude Skills marketplace에서 *바인딩 후보가 될 만한 Skill*을 다대다 매핑. 없으면 빈칸으로 둠(향후 후보 큐).
- **산출**: `capability_skill_map.yaml`.
- **DoD**: 30개 중 *최소 50%* 가 1건 이상 Skill에 매핑됨. 매핑 근거(short note)가 항목마다 존재.
- **규모**: M.

#### v0.2-D5. Capability × Purpose 매트릭스 (확정판)
- **선행**: D1.
- **목적**: §8.3의 30(capability) × 7(purpose) = 210셀을 ✅/⚠️/🚫로 채운다.
- **산출**: `capability_purpose_matrix.csv` + 사람 읽기 좋은 md.
- **DoD**: 부록 A 3팀 시나리오에서 *어떤 capability도 잘못된 팀에 들어가지 않음* (manual review). ⚠️ 셀에는 *조건(예: 어떤 도메인에서 허용)* 이 short note로 함께 적힘.
- **규모**: M.

#### v0.2-D6. SQLite 13테이블 DDL (Library 7 + Lineage 6)
- **선행**: D3.
- **목적**: §10.5 Lineage 6테이블 + §11.3 Library 7테이블의 *정확한 컬럼·타입·인덱스·FK*를 확정.
- **산출**: `schema_library.sql`, `schema_lineage.sql` + 마이그레이션 0001.
- **DoD**: 인메모리 SQLite에 적재 후 (a) WD 한 건 insert/조회, (b) TaskRun 한 건 + PRODUCED/CONSUMED 엣지 추가, (c) "최종 WD의 조상 모두 찾기" recursive CTE 쿼리가 통과.
- **규모**: M~L.

#### v0.2-D7. Judge Role 카탈로그
- **선행**: D2, D3.
- **목적**: §4.5에서 분리하기로 한 Judge Role들의 *최소 3종* 정의 — `quality_judge`, `citation_judge`, `rule_judge`.
- **산출**: `judge_roles.yaml` — 각 Judge는 시스템 프롬프트, output_schema, 입력 WD kind 한정, eval_check 항목 매핑.
- **DoD**: WD 예제 7건(D3에서 만든)에 각 Judge가 평가를 시도해 *output_schema를 항상 만족*하는 응답 형식이 나옴(LLM 호출은 mock 가능).
- **규모**: M.

### Wave 3 — 통합 명세 (1건)
모든 wave 1·2를 입력으로 받음.

#### v0.2-D8. 어댑터 인터페이스 명세 (LangGraph + CrewAI)
- **선행**: D1~D7.
- **목적**: TeamBlueprint(IR) → 어댑터 산출물 사이의 *함수 시그니처와 변환 규칙*을 확정. 어댑터를 짜는 사람이 추가 질문 없이 구현 가능한 수준.
- **산출**: `adapter_spec.md`
  - `compile_blueprint(blueprint: TeamBlueprint) → AdapterArtifact`
  - 입력 IR의 각 필드가 어댑터 산출의 어디로 가는지 1:1 매핑표 (각 어댑터별)
  - 룰 `compiles_to` → 어댑터 처리 규칙
  - WD 발행·Lineage 기록의 *책임 소재* (어댑터 vs. 공통 런타임)
- **DoD**: 어댑터 미구현 상태에서, 부록 A의 Team A 블루프린트가 두 어댑터의 mock compile을 통과해 *코드 골격 텍스트*가 생성된다.
- **규모**: L.

### v0.2 종료 게이트 (Acceptance)
다음이 *모두* 성립할 때 v0.3으로 진입:
1. Wave 1~3의 8개 산출이 각각의 DoD를 충족.
2. *부록 A* 시나리오를 D1~D7로 표현했을 때 *빠진 칸이 없다*.
3. 신규 도메인 시나리오 1건이 같은 산출만으로 표현 가능 (커버리지 확인).
4. 결정 사항 D-001 ~ D-009 위반 없음 (정적 검토).

---

## 3. v0.3 — LangGraph 어댑터 PoC

### 진입 조건
v0.2 종료 게이트 통과.

### 작업 분해
| ID | 내용 |
|---|---|
| v0.3-T1 | 공통 런타임(WD 저장·Lineage append·Run Report base) — 어댑터 중립 |
| v0.3-T2 | LangGraph 어댑터 (Role→Node, Topology→edge 매핑, prompt_snippet 주입) |
| v0.3-T3 | Executor: 단일 wave 디스패처 (병렬은 v0.4) |
| v0.3-T4 | Run Report v1 (Gantt + WD 트리, 정적 HTML) |
| v0.3-T5 | 예제 명세 1건 end-to-end 통과 |

### 종료 조건 (DoD)
부록 A의 Team C 같은 *단일 Purpose 팀*을 LangGraph로 실행 → WD final + Lineage 완전 + Run Report 자동 생성 + 결정론적 hash.

### 위험
- LangGraph state TypedDict와 IR Role I/O schema 간 변환에서 누락 가능. 골든파일 테스트로 방어.
- Token 비용 누적 가시화 필수 (Run Report에 표시).

---

## 4. v0.4 — CrewAI 어댑터 + Library + 멀티팀

### 진입 조건
v0.3 단일팀 흐름이 *3종 이상 도메인 시나리오*에서 결정론적으로 작동.

### 작업 분해
| ID | 내용 |
|---|---|
| v0.4-T1 | CrewAI 어댑터 (D-006 범위) |
| v0.4-T2 | 병렬 wave 디스패처 (§10.3) + agent_workloads 처리 (§10.4) |
| v0.4-T3 | Mission 컨테이너 + 팀 간 핸드오프 (§10.7) |
| v0.4-T4 | Template Library 검색 (SQLite + 벡터 인덱스) |
| v0.4-T5 | fork 시나리오: 라이브러리에서 기존 Blueprint를 *변형*해 새 프로젝트 적용 |

### 종료 조건 (DoD)
부록 A의 3팀 Mission이 *두 어댑터 어느 쪽으로도* 동일한 최종 WD를 만든다(LLM 비결정성을 제외한 구조 동일성).

### 위험
- 두 어댑터의 *셈맨틱 미세 차이*가 IR 중립성에 균열을 낼 수 있음. 같은 IR로 양쪽이 같은 lineage 모양을 내는지 비교 테스트 필요.

---

## 5. v0.5 — MVP

### 진입 조건
v0.4 멀티팀 흐름이 *두 어댑터에서 비교가능한 산출*을 낸다.

### 작업 분해
| ID | 내용 |
|---|---|
| v0.5-T1 | Judge Role 기반 Evaluator 활성화 (자동 점수 + 위반 목록) |
| v0.5-T2 | 룰 위반·Purpose drift 런타임 가드 (§7.4, §8.8) |
| v0.5-T3 | auto-cascade 재실행 (§10.6.2 가드 포함) |
| v0.5-T4 | 고급 Lineage 뷰 (그래프 노드-엣지 시각화 토글) |
| v0.5-T5 | 외부 사용자 1명 베타: 자기 명세로 end-to-end |

### 종료 조건 (DoD)
사용자가 *자기 명세 1건*을 던지고 (a) 자동 구성된 팀, (b) 산출 WD, (c) Run Report, (d) 한 번의 재실행 cascade를 모두 자기 PC에서 본다.

### 위험
- auto-cascade가 예산을 잡아먹는 케이스가 시작점부터 자주 발견될 수 있음 → cost_cap 디폴트를 보수적으로.
- Judge Role의 평가 편향(LLM-as-judge 한계) — 평가 결과의 *분산*을 함께 표시.

---

## 6. v0.6 — AutoGen 어댑터 & 진화

### 진입 조건
v0.5 MVP 사용 데이터 누적(최소 N=20개 실행), 표준 섹션 승격 후보가 큐에 쌓이기 시작.

### 작업 분해
| ID | 내용 |
|---|---|
| v0.6-T1 | AutoGen 어댑터 (IR 중립성 stress test) |
| v0.6-T2 | 그래프 DB 도입 여부 재평가 (Lineage 쿼리 부하 측정 기반) |
| v0.6-T3 | Extra WD → 표준 섹션 *승격 사이클* 첫 가동 (30일/10팀 임계 알림 + 사용자 검토 UI) |
| v0.6-T4 | Library에 축적된 Template의 *retrospective 품질 분석* — 어떤 패턴이 잘 됐고 어떤 게 망했나 |

### 종료 조건 (DoD)
- AutoGen으로 부록 A 3팀 Mission이 *IR 수정 없이* 작동.
- 표준 섹션 1개 이상이 자동 큐를 통해 *실제 승격*됨 (또는 명시적으로 "승격 후보 없음"이 사용자에게 보고됨).

---

## 7. 체크포인트와 의사결정 지점

| 시점 | 누가 | 무엇을 확인 | 가능한 결정 |
|---|---|---|---|
| v0.2 Wave 1 종료 | 사용자 + Claude | 어휘(D1)·룰(D2)·WD(D3)가 부록 A를 표현하는가 | 어휘 보정 / 룰 추가 / 스키마 수정 / 계속 진행 |
| v0.2 Wave 2 종료 | 사용자 + Claude | 매트릭스·Skills 매핑·SQLite DDL·Judge가 자기 영역을 일관되게 잡았는가 | 항목별 수정 / 계속 진행 |
| v0.2 종료 (게이트) | 사용자 | 위 게이트 4조건 통과 | v0.3 착수 / v0.2 보완 |
| v0.3 종료 | 사용자 | 단일팀 결정론적 흐름 | v0.4 착수 |
| v0.4 종료 | 사용자 | 멀티팀 + 두 어댑터 동등성 | v0.5 착수 |
| v0.5 MVP | 외부 사용자 | end-to-end 사용성·UX | v0.6 착수 / UX 보완 |
| v0.6 종료 | 사용자 | IR 중립성 입증 + 진화 사이클 가동 | 후속 (개선·확장 vs. 다른 방향) |

각 게이트마다 *통과 못한 항목 목록* 을 그대로 다음 wave의 work list 앞부분에 붙인다(롤백 X, 보완 O).

---

## 8. 리스크와 완화

| 리스크 | 영향 | 완화 |
|---|---|---|
| Core Capability 30개가 도메인 커버리지에 부족함 | v0.2 Wave 1에서 발견되면 ontology 확장 | 부록 A + 신규 도메인 1건으로 사전 stress test (D1 DoD에 포함) |
| Base Rule Set의 `compiles_to`에 *실행 가능한 값*을 못 채움 | 룰이 문서용에 그침 | D2 DoD에 "결정론적 컴파일 가능"을 못 박음 |
| 두 어댑터 사이의 셈맨틱 미세 차이로 IR이 누수 | v0.4에서 발견되면 IR 수정 필요 | v0.3 종료 시 LangGraph로 *abstract IR test suite*를 먼저 작성. v0.4에서 동일 suite를 CrewAI로 통과시킴 |
| auto-cascade 비용 폭발 | v0.5에서 사용자 분노 | cost_cap·debounce·loop 감지를 *항상 on* + Run Report 최상단에 비용 카드 |
| Judge Role의 LLM 비용/지연 | 평가가 병목 | Judge에 캐시 + 같은 hash WD에 대해 결과 재사용 |
| Claude Skills 매핑 신선도 | marketplace가 변하면 매핑이 만료 | 매핑 테이블에 `last_verified` 컬럼 + 정기 재검증 (v0.5 운영 task) |

---

## 9. 즉시 시작 권장 (가장 영향이 큰 한 가지)

> 가장 먼저 시작할 항목 = **v0.2-D1 Core Capability Ontology (30개)**.
>
> *왜*: D4·D5·D7이 모두 여기에 매달려 있어 *이게 흔들리면 wave 2 전체가 흔들린다*. 다만 D2(Base Rule Set)·D3(WD JSON Schema)는 D1과 독립이라 *함께 병렬*로 진행 가능.
>
> 권장 첫 작업: D1·D2·D3 동시 착수 → 1차 초안 완료 시 사용자 리뷰 → 보정 후 Wave 2 진입.

---

## 10. 산출 파일 트리 (최종 모습 예시)

```
작업을 위한 Agent 팀 만들기/
├── Agent_Team_Auto_Composition_Design_v0.1.md      (v0.1.4 — 본 설계)
├── Decisions_v0.2_Discussion.md                    (결정 아카이브)
├── Project_Plan_v0.2_and_Beyond.md                 (본 문서)
└── v0.2/
    ├── core_capabilities.yaml                      (D1)
    ├── base_rules.yaml                             (D2)
    ├── wd_v1.schema.json                           (D3)
    ├── wd_examples/                                (D3)
    │   ├── research_minimal.json
    │   ├── analysis_minimal.json
    │   └── ...
    ├── capability_skill_map.yaml                   (D4)
    ├── capability_purpose_matrix.csv               (D5)
    ├── capability_purpose_matrix.md                (D5, 사람 읽기용)
    ├── schema_library.sql                          (D6)
    ├── schema_lineage.sql                          (D6)
    ├── judge_roles.yaml                            (D7)
    └── adapter_spec.md                             (D8)
```

*문서 끝. v0.2 착수 신호를 주시면 D1·D2·D3 동시 진행으로 들어갑니다.*
