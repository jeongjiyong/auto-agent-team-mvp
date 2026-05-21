# Agent 팀 자동 구성 시스템 — 개념 설계 v0.1.5

> **문서 목적**: 프로젝트 명세를 입력받아 harness 아키텍처(LangGraph / CrewAI 류 오케스트레이션) 위에서 동작하는 Agent 팀을 자동으로 구성·실행하고, 그 산출물을 다시 새로운 팀 구성에 활용할 수 있도록 하는 시스템의 1차 개념 설계.
>
> **버전**: 0.1.5 (개념 설계 / Conceptual Design)
> **작성일**: 2026-05-21
> **작성자**: Jiyong (with Claude)
> **상태**: Draft — 구조 합의 완료, v0.2 Wave 1 산출 통과, Wave 2 대기
> **0.1 → 0.1.1 변경점**:
> - 횡단 정책(Policy/Rule) 시스템 추가 — §3.2, §6.2, §7(신규)
> - Team Purpose 및 멀티팀(Mission) 구성 도입 — §8(신규), §6 `purpose` 필드, §4.3 절차 갱신
>
> **0.1.1 → 0.1.2 변경점**:
> - 실행 모델 및 문서 프로토콜 추가 — §10(신규): Task 병렬화, Agent의 다중 task 처리, Work Document 표준, Lineage 그래프, 재실행 시 문서 업데이트 시맨틱스
> - §4.5 Executor & Evaluator 갱신 (상세는 §10에 위임)
> - 부록 A에 실행·문서 흐름 예시 추가
>
> **0.1.2 → 0.1.3 변경점 (결정 사항 확정)**:
> - WD content 표준화 = **강제(enforced)**. Purpose별 권장 섹션이 *디폴트이자 필수*. 예외적으로 **Extra WD** 절차로 추가/대체 가능 (§10.2.1, §10.2.2)
> - Stale cascade 디폴트 = **`auto-cascade`** 로 확정. 안전 가드(깊이 상한·팀 경계 확인)는 유지 (§10.6.2)
> - §12.3 열린 질문에서 해당 두 항목 제거, §12.4 결정 기록(Decision Log) 신설
>
> **0.1.4 → 0.1.5 변경점 (WD 포맷 결정)**:
> - D-010 WD 직렬화 포맷 = **Frontmatter (YAML) + Markdown 본문 하이브리드 (`.wd.md`)** — §10.2, §10.2.1, §10.2.2 갱신
> - Frontmatter 슬림 스키마(`wd_v1_md.schema.json`) + 본문 H2 섹션 규칙(`wd_v1_md_body_sections.yaml`)로 검증력 동등 보존
> - Canonical form(hash 계산) 정의 추가 — §10.2.3 신규
> - D6 SQLite 스키마는 `frontmatter_json` + `body_md` 두 컬럼으로 분리(D6 시 반영)
>
> **0.1.3 → 0.1.4 변경점 (남은 결정 7건 일괄 확정)**:
> - D-003 Capability Ontology = **하이브리드** (자체 코어 30개 + Claude Skills 매핑) — §4.2, §8.3
> - D-004 저장소 = **SQLite 통일** + Library에 벡터 인덱스 부착 — §10.5, §11.3, §13
> - D-005 시스템 프롬프트 추상화 = **중간(6~8개 표준 변수)** — §5
> - D-006 추가 Harness = **v0.5까지 LangGraph+CrewAI만**, v0.6에 AutoGen 검토 — §9, §13
> - D-007 Evaluator = **Judge Role 분리** — §4.5, §11.4
> - D-008 Lineage UX = **디폴트 Gantt+트리, 그래프는 토글** — §10.8
> - D-009 Extra WD enum = **5개**(`meeting_notes`/`design_board`/`raw_dataset`/`decision_log`/`ad_hoc`) + 승격 임계 **30일/10팀** — §10.2.2
> - §12.3 모든 열린 질문 해소, §12.4 Decision Log에 D-003~D-009 추가

---

## 1. 개요 (Executive Summary)

### 1.1 무엇을 만드는가
프로젝트 명세 문서(자연어로 작성된 요구사항·목표·제약) 한 건을 입력받아, **그 프로젝트를 수행하기에 적합한 Agent 팀의 구성(roles, tools, workflow, orchestration graph)을 자동으로 도출**하고, 선택된 harness(LangGraph 또는 CrewAI 등) 위에서 실행 가능한 형태로 컴파일하는 메타-에이전트(meta-agent) 시스템.

### 1.2 왜 필요한가
- 일반적인 멀티 에이전트 프레임워크는 *팀을 사람이 손으로 설계*해야 한다. 새 프로젝트마다 role/tool/graph를 매번 재정의하는 비용이 크다.
- 명세만 던지면 그에 맞는 팀이 자동으로 조립되어 실행되는 "**팀 컴파일러(Team Compiler)**"가 있으면, 프로젝트 → 결과물 사이의 사이클이 단축된다.
- 산출물을 다시 학습 신호로 활용하면 동일 도메인의 후속 프로젝트는 **이전 팀의 변형(fork)**으로 빠르게 구성할 수 있다.

### 1.3 핵심 차별점
| 항목 | 일반적인 멀티 에이전트 프레임워크 | 본 시스템 |
|---|---|---|
| 팀 정의 | 사람이 직접 코딩 | 명세에서 자동 도출 |
| Harness 종속성 | 한 프레임워크에 lock-in | 추상 정의 → 다중 harness 컴파일 |
| 산출물 재사용 | 결과만 보관 | 결과물 → 팀 템플릿으로 환원 |

### 1.4 비범위 (Out of Scope, v0.1 기준)
- 실제 Agent 실행 인프라(서빙/스케일링) — 1차 설계에서는 *컴파일러 단*까지만 정의한다.
- 결제·인증 등 운영성 요소.
- 멀티 테넌트 격리.

---

## 2. 핵심 개념 (Vocabulary)

아래 용어는 본 문서 전반에서 일관되게 사용한다.

- **Project Spec**: 자연어 + (선택적) 구조화 필드로 작성된 프로젝트 명세 문서. 시스템의 1차 입력.
- **Capability**: "코드 작성", "리서치", "검수", "데이터 정제" 같은 *역량 원자(atom)*. Role의 구성 단위.
- **Role**: 하나의 Agent가 담당할 역할 정의. (이름, 책임, 보유 capability, 도구 목록, 시스템 프롬프트 템플릿, I/O 스키마)
- **Team Topology**: 여러 Role 사이의 협업 구조. 계층형(Hierarchical) / 평면형(Flat / Round-robin) / 그래프형(DAG) / 토론형(Debate) 등.
- **Team Blueprint**: Role 집합 + Topology + 공유 메모리 정책을 *harness-중립적*으로 표현한 IR(Intermediate Representation).
- **Harness**: Agent 실행 런타임. 본 설계에서는 LangGraph / CrewAI를 1차 타겟으로 한다.
- **Compiler / Adapter**: Team Blueprint를 특정 harness용 실행 코드/구성으로 변환하는 모듈.
- **Artifact**: 팀이 실행되어 만들어낸 산출물(코드, 문서, 데이터 등).
- **Team Template**: Artifact + 당시 Team Blueprint + 평가 결과를 묶어 재사용 가능한 형태로 보관한 *팀 레시피*.
- **Policy / Rule**: 팀과 Role의 행동을 제약하거나 요구하는 *횡단 규칙*. 시스템 기본(Base) 룰과 사용자 정의(User) 룰로 나뉘며, 적용 범위는 *전역 / 팀 / 특정 Role* 세 단계. 자세한 모델은 §7.
- **Rule Set**: 한 팀 실행에 실제로 적용된 룰들의 최종 머지 결과(우선순위·충돌 해소 완료). Role의 시스템 프롬프트·도구 권한·평가 기준으로 컴파일된다.
- **Team Purpose**: 팀이 부여받는 *단일 목적*(`research / analysis / planning / design / development / testing / delivery` 등). 팀의 응집도와 책임 경계를 정의하며, 이 목적의 경계를 벗어나는 capability는 팀에 포함될 수 없다. 자세한 모델은 §8.
- **Mission**: 한 프로젝트가 여러 Purpose를 포괄할 때, 목적별로 분리된 *다수의 TeamBlueprint*와 팀 간 핸드오프 DAG를 묶는 상위 컨테이너.
- **Work Document (WD)**: 모든 Task의 산출물을 담는 표준 문서 단위. *유일한 핸드오프 통화*로, agent ↔ agent / 팀 ↔ 팀 사이의 입출력은 모두 WD로 이루어진다. 버전 관리되며 재실행 시 새 버전이 발행된다. 자세한 스키마는 §10.2.
- **Execution Plan**: TeamBlueprint(또는 Mission) → 실제 실행 가능한 *Task DAG + 병렬 그룹 + Agent 할당* 으로 풀어낸 계획. §10.3.
- **Lineage Graph**: "어떤 Agent가 어떤 Task로 어떤 문서를 만들었고, 그 문서를 누가 입력으로 사용했는가"를 기록하는 *생산–소비 그래프*. 모든 실행은 이 그래프에 누적된다. §10.5.

---

## 3. 시스템 아키텍처 (High-Level Architecture)

본 시스템은 **5개 레이어**로 구성되고, 모든 레이어를 횡단하는 **Policy/Rule 레이어**가 존재한다. 위에서 아래로 데이터가 흐르고, 마지막 레이어가 첫 레이어로 피드백된다.

```
                ┌──────────────────────────────────────┐
                │  Policy / Rule Layer  (횡단 / §7)     │
                │   Base Rules + User Rules            │
                │   scope: global / team / role        │
                └─────────────────┬────────────────────┘
                                  │ (각 레이어 입력에 머지)
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│ L1. Spec Ingestion        명세 입력·정규화                       │
│     (Markdown/Docx/Text → 정규화된 ProjectSpec 객체)             │
├─────────────────────────────────────────────────────────────────┤
│ L2. Analysis & Decomposition   분석·과업 분해                    │
│     · 목표/제약/산출물 추출                                       │
│     · 필요 Capability 목록 추론                                   │
│     · Task DAG 초안 생성                                          │
├─────────────────────────────────────────────────────────────────┤
│ L3. Team Composition      팀 설계                                │
│     · Capability → Role 묶기 (clustering)                       │
│     · Topology 선택 (계층/평면/DAG/토론)                          │
│     · Rule Set 머지·검증                                         │
│     · Team Blueprint(IR) 출력                                    │
├─────────────────────────────────────────────────────────────────┤
│ L4. Harness Compilation   하니스 컴파일                          │
│     · LangGraph Adapter  ─┐                                      │
│     · CrewAI    Adapter  ─┼→ 실행 가능한 Agent 팀                 │
│     · (추가 어댑터)       ─┘ (룰 → 프롬프트/툴/가드)              │
├─────────────────────────────────────────────────────────────────┤
│ L5. Execution & Feedback  실행·피드백 (상세 §10)                  │
│     · Execution Plan(병렬 wave) 디스패치                          │
│     · Task 결과 → Work Document (버전 관리·재실행 시 +1)          │
│     · Lineage Graph 자동 누적 (누가-무엇으로-어디로)              │
│     · 룰 위반 / Purpose drift 검출 → Evaluator                    │
│     · 평가(Eval) → Team Template 저장소로 환원                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                  ┌────────────────────────┐
                  │  Team Template Library │── (L3가 참조: warm-start)
                  └────────────────────────┘
```

### 3.1 데이터 흐름 다이어그램 (Mermaid)

```mermaid
flowchart TD
    A[Project Spec<br/>자연어/문서] --> B[L1. Spec Ingestor]
    B --> C[Normalized ProjectSpec]
    C --> D[L2. Analyzer]
    D --> E[Capability List<br/>+ Task DAG]
    E --> F[L3. Team Composer]
    TL[(Team Template Library)] -.warm-start.-> F
    PR[(Policy Store<br/>Base + User Rules)] -.룰 머지.-> F
    PR -.룰 머지.-> H
    PR -.룰 위반 검사.-> L
    F --> G[Mission / Team Blueprint - IR<br/>+ Rule Set + Purpose]
    G --> H{L4. Compiler}
    H -->|adapter| I[LangGraph Runtime]
    H -->|adapter| J[CrewAI Runtime]
    I --> EX[L5. Executor<br/>Execution Plan · 병렬 Wave]
    J --> EX
    EX --> WD[(Work Document Store<br/>버전 관리)]
    EX --> LG[(Lineage Graph<br/>append-only)]
    WD --> EX
    WD --> L[L5. Evaluator<br/>+ Run Report]
    LG --> L
    L -->|성공/실패 신호| TL
    L -->|개선 제안| F
```

### 3.2 횡단 레이어로서의 Policy/Rule
정책은 *세로로 흐르지 않고 가로로 영향을 준다*. 한 자리에 박혀 있지 않은 이유는 적용 지점이 여러 곳이기 때문이다.
- **L3 입력**: 룰이 capability 요구를 추가하거나(예: "모든 산출물은 reviewer를 거친다" → Reviewer role 강제) Topology 선택을 제한한다.
- **L4 입력**: 룰이 시스템 프롬프트, 도구 allowlist, 종료 조건으로 컴파일된다.
- **L5 입력**: 룰이 평가 항목으로 변환되어 위반 여부를 측정한다.

따라서 정책은 *세 번 머지된다*: (Base ⊕ Team ⊕ Role) → Rule Set. 머지 규칙은 §7.3.

### 3.3 핵심 원칙
1. **Harness 중립성**: L3까지는 어떤 프레임워크도 모른다. L4에서만 알게 한다 → 새 harness 추가 시 어댑터만 작성하면 된다.
2. **결정론과 LLM의 분리**: 스키마 검증·DAG 위상정렬·도구 매칭은 결정론적 코드, "이 명세에는 리서처가 필요한가?" 같은 판단은 LLM. 두 계층을 섞지 않는다.
3. **재사용 우선**: L3는 항상 Team Template Library를 먼저 조회한 뒤 새로 만든다. 처음부터 짓는 것은 fallback.
4. **관찰 가능성**: 모든 단계의 입출력은 IR로 남기고, 그대로 재현/재실행 가능해야 한다.

---

## 4. 컴포넌트 상세

### 4.1 L1 — Spec Ingestor
- **입력**: `.md`, `.docx`, `.txt`, 그리고 (선택) 첨부된 산출물 샘플
- **출력**: `ProjectSpec` 객체

```yaml
ProjectSpec:
  title: string
  summary: string                # LLM이 명세를 1-3문장으로 요약
  goals:        [string]
  deliverables: [string]         # "보고서", "API 서버" 등
  constraints:  [string]         # 기한, 기술 스택 제한, 컴플라이언스 등
  domain_tags:  [string]         # warm-start 검색용
  raw_text:     string           # 원문
```
- 정규화 단계에서 잡지 못한 모호함은 *질문 목록*으로 별도 저장(사용자에게 되묻거나 L2가 가정 후 진행).

### 4.2 L2 — Analyzer & Decomposer
두 가지 출력을 만든다.

**(a) Capability Demand Vector**
- **Capability Ontology = 하이브리드 (D-003)**: 자체 코어 30개(closed set) + Claude Skills marketplace 매핑.
- 코어 ontology에 대해 *필요/불필요/선택* 점수를 매긴다.
- 매칭되는 외부 Skill이 있으면 그 Skill을 capability에 *바인딩 후보*로 첨부(L3에서 도구로 채택될 수 있다).
- 예) `{ research_web: required, write_long_doc: required, code_python: optional, legal_review: not_needed, ... }`
- 코어 외 신규 capability 후보는 *사용자 승인 후* 매핑 테이블에 등록(환각 방지).

**(b) Task DAG (초안)**
- "리서치 → 초안 작성 → 검수 → 최종본" 같은 흐름. 정해진 답은 없고, L3가 이를 참고해 Topology를 고른다.
- 노드: `{ id, description, requires: [capabilities], produces: [artifact_type] }`
- 엣지: 산출물 의존성

> **설계 메모**: L2는 LLM 호출 비용이 가장 큰 단계다. 입력 spec과 출력 페어를 캐싱하고, *같은 도메인 태그*면 동일 분석을 재활용하도록 한다.

### 4.3 L3 — Team Composer
가장 흥미로운 레이어. 다음을 결정한다.

1. **Purpose Decomposition (§8)**: ProjectSpec과 Task DAG로부터 필요한 Purpose 집합을 추출하고, Task를 Purpose별로 그룹핑한다. 단일 Purpose이면 단일 팀, 여러 Purpose이면 **팀-당-Purpose**로 분할하고 Mission DAG를 만든다.
2. **Warm-start 조회**: `purpose + domain_tags + capability vector`로 Team Template Library를 검색. 유사도가 임계치 이상이면 그 템플릿을 fork해서 시작. (Purpose는 가장 강한 검색 신호)
3. **Role Clustering** (팀 단위 반복): capability들을 묶어 N개의 Role로 만든다.
   - 휴리스틱 1: "함께 호출되는 capability는 같은 role"
   - 휴리스틱 2: "검수(critic) capability는 반드시 다른 role로 분리" — self-review의 약점을 피한다.
   - 휴리스틱 3: "role 수는 *과업 수의 √* 근처에서 출발" (경험치, 추후 튜닝)
   - **휴리스틱 4 (Purpose Boundary, hard)**: 팀의 Purpose에서 §8.3 매트릭스가 🚫인 capability는 해당 팀의 어떤 Role에도 포함하지 않는다. ⚠️ 인 capability는 사용자 확인 후 통과.
4. **Topology 결정**:
   - 산출물이 *단일 문서/코드*면 → **Hierarchical**(리더 + 전문가들 + 검수)
   - 산출물이 *여러 병렬 트랙*이면 → **DAG**
   - 의사결정·평가가 핵심이면 → **Debate**(상반된 입장 2명 + 중재자)
   - 단순 조사·요약은 → **Flat / Pipeline**
5. **Rule Set 머지 (§7.3)**: Base ⊕ Mission ⊕ Team ⊕ Role 룰을 결정론적으로 머지하고 `compiles_to` 검증.
6. **Team Blueprint(IR) 출력** — §6 참조. 다중팀이면 Mission(§8.5)으로 묶어서 출력.

### 4.4 L4 — Harness Compiler
어댑터 패턴. 각 어댑터는 같은 IR을 받아 자기 런타임용 산출물을 만든다.

| Adapter | 산출 형태 |
|---|---|
| LangGraph | `StateGraph` 정의 Python 모듈 + 노드 함수 stub |
| CrewAI    | `Crew(agents=[...], tasks=[...], process=...)` 코드 |
| (추가)    | AutoGen, OpenAI Swarm 등 |

§7에서 두 harness의 차이와 매핑 방식을 상세히 다룬다.

### 4.5 L5 — Executor & Evaluator
- **Executor (상세 §10)**: 어댑터가 만든 코드를 실행하되, 단순 실행에 그치지 않고 *Execution Plan*에 따라 task를 병렬/순차로 디스패치하고 각 task의 산출물을 **Work Document**로 표준화하여 저장한다. 모든 생산-소비 관계는 **Lineage Graph**에 누적된다.
- **Evaluator**: 산출물 vs `ProjectSpec.deliverables/goals` 비교 + Rule Set 위반 검출 + Purpose drift 체크. **별도 Judge Role(들)** 로 구현(D-007) — 평가 종류별로 `quality_judge`, `citation_judge`, `rule_judge` 등이 분화. 작업 Role과 컨텍스트 분리로 self-judge bias 회피.
- **Team Template 환원**: 성공/실패 신호와 함께 `Team Blueprint + WD set + Eval` 묶음을 Library에 저장.

---

## 5. Agent Role 스키마

```yaml
Role:
  id: string                       # "researcher_01"
  name: string                     # "Domain Researcher"
  responsibility: string           # 1-2 문장
  capabilities: [string]           # capability ontology의 원자들
  tools: [ToolBinding]             # 아래 참조
  system_prompt_template: string   # 표준 6~8개 변수 슬롯 (D-005)
                                   # {purpose_boundary} {rules_block}
                                   # {role_responsibility} {tools_summary}
                                   # {output_schema_summary} {handoff_context}
                                   # (+ 필요시 ≤2개 도메인별 슬롯)
  input_schema:  JSONSchema
  output_schema: JSONSchema
  memory_policy:
    scope: [private | team | global]
    retention: ephemeral | per_run | persistent
  rules:                           # 이 Role에 직접 부여된 룰 (§7 참조)
    inherited: [rule_id]           # team/base에서 내려온 룰 (참조만)
    overrides: [Rule]              # 이 Role에 한정해 추가/완화/금지

ToolBinding:
  name: string                     # "web_search", "code_exec", "doc_writer"
  required: bool
  constraints: object              # rate limit, allowlist 등
```

**왜 input/output schema가 필수인가**: harness 마다 메시지 형식이 다르다. role의 I/O를 스키마로 못 박아두면 어댑터가 변환할 수 있다. 또한 *upstream role의 output이 downstream role의 input과 맞는지*를 컴파일 타임에 검증할 수 있다.

---

## 6. Team Blueprint (IR)

Role들의 집합 + 그들 사이의 그래프 + 공유 자원 + 룰 셋.

### 6.1 스키마

```yaml
TeamBlueprint:
  version: "0.1.1"
  project_ref: string              # ProjectSpec id (또는 Mission.id)
  purpose:                         # 팀의 단일 목적 (§8)
    id: research | analysis | planning | design | development | testing | delivery | custom
    custom?: { name: string, definition: string }
    boundary_statement: string     # "이 팀은 ~만 한다, ~는 하지 않는다"
    out_of_scope: [string]
  topology:
    kind: hierarchical | flat | dag | debate
    edges: [{ from: role_id, to: role_id, condition?: string }]
    leader?: role_id               # hierarchical일 때
  roles: [Role]                    # 모든 Role의 capabilities는 purpose의 적격성 매트릭스(§8.3)를 통과해야 함
  shared:
    memory:    [MemoryStore]
    artifacts: [ArtifactStore]
  termination:
    kind: max_turns | goal_satisfied | external
    params: object
  observability:
    trace_sink: string
  rules:                           # 이 팀에 적용되는 룰 (§7)
    base_ref:    string            # 적용된 Base Rule Set 버전
    team_rules:  [Rule]            # 팀 전체에 부여된 사용자 룰
    role_rules:                    # 특정 role에 한정된 룰
      <role_id>: [Rule]
    merged:      RuleSet           # L3가 머지·검증을 마친 결과 (캐시)
```

이 IR이 본 시스템의 "**계약**"이다. 위 스키마만 안정적이면, 상위(L3) 변화와 하위(L4) harness 변화가 서로 격리된다.

### 6.2 Rule Set의 위상
`rules.merged`는 **L3의 산출이자 L4의 입력**이다. L4 어댑터는 `merged`만 보고 작동해야 하며, 원본 base/team/role 룰을 따로 다시 머지하지 않는다(중복·불일치 방지).

---

## 7. Policy / Rule 시스템

> 모든 팀에 *기본으로 적용되는 공통 룰*과, 프로젝트 단위로 사용자가 *전체 또는 특정 Role에 부여하는 추가 룰*을 일관되게 다루기 위한 횡단 시스템.

### 7.1 설계 목표
1. **기본값 보장**: 사용자가 아무 룰도 지정하지 않아도, 보편적으로 지켜야 할 기본 룰이 자동 적용된다.
2. **명시적 확장**: 사용자는 룰을 *추가*하거나 *완화*할 수 있고, 그 결과가 어느 Role에 어떻게 적용됐는지 한눈에 볼 수 있어야 한다.
3. **범위 분리**: 룰이 "팀 전체"인지 "특정 Role"인지 분명히 나뉘어 있어야 한다.
4. **결정론적 머지**: 동일 입력 → 동일 Rule Set. 머지 결과는 사람이 읽을 수 있는 형태로 IR에 저장된다.
5. **컴파일 가능**: 모든 룰은 결국 *(시스템 프롬프트 문장 / 도구 권한 제약 / 평가 항목)* 중 하나 이상으로 환원된다 — 추상적인 선언만 남아 있으면 안 된다.

### 7.2 Rule 모델

```yaml
Rule:
  id: string                       # "base.cite_sources" 또는 "user.no_pii_in_logs"
  source: base | user              # 시스템 기본 / 사용자 정의
  scope:  global | team | role     # 적용 범위
  target?: role_id                 # scope=role일 때만
  kind:   behavioral               # "출처를 항상 명시한다"
        | tooling                  # "외부 네트워크 도구는 reviewer만 사용"
        | communication            # "출력은 한국어, 존댓말"
        | quality                  # "산출물은 정해진 스키마를 따른다"
        | safety                   # "PII는 로그에 남기지 않는다"
        | process                  # "초안 후 반드시 reviewer를 거친다"
  statement: string                # 사람이 읽는 자연어 룰 본문
  enforcement: hard | soft         # hard=차단/실패, soft=경고/감점
  priority: number                 # 동일 scope 내 충돌 시 큰 값이 우선 (기본 0)
  compiles_to:                     # 이 룰이 어떻게 실행에 반영되는지 (선언)
    prompt_snippet?: string        # 시스템 프롬프트에 삽입할 문장
    tool_constraints?: object      # 예: { deny: ["web_search"] }
    eval_check?:
      name: string                 # Evaluator가 실행할 체크 식별자
      params: object
  rationale?: string               # 왜 이 룰이 있는가 (감사 용)
```

> `compiles_to`가 비어 있는 룰은 *문서용·인간 참고용*에 그치며 실행에 영향이 없다 — L3가 경고를 띄운다.

### 7.3 머지 알고리즘 (Base ⊕ Team ⊕ Role → Rule Set)

L3가 수행하는 결정론적 절차:

1. **수집**: Base Rule Set + Team Rules(`team_rules`) + 각 Role의 `role_rules`를 모은다.
2. **정규화**: 같은 `id`가 둘 이상이면 더 좁은 scope가 *덮어쓰기 후보*가 된다 (global → team → role).
3. **덮어쓰기 가능성 판정**:
   - 덮어씌우려는 쪽이 `source=user`이고 원본이 `enforcement=hard, source=base`이면 → **거부**(L3가 사용자에게 명시적 확인을 요구).
   - 그 외에는 *좁은 scope*가 *넓은 scope*를 덮어쓴다.
4. **충돌 해소**(같은 scope 내 모순):
   - `enforcement=hard`가 `soft`보다 항상 우선.
   - 동급이면 `priority` 큰 쪽.
   - 그래도 동률이면 **거부**(L3가 사용자에게 결정 요구).
5. **검증**: 모든 잔존 룰에 `compiles_to`가 최소 하나는 존재하는지 확인.
6. **확정**: `TeamBlueprint.rules.merged`에 저장.

`merged`는 *(role_id → [Rule], team-wide → [Rule])* 의 평탄화된 뷰를 함께 포함해 L4가 곧장 사용할 수 있도록 한다.

### 7.4 L4에서의 컴파일

| compiles_to 키 | LangGraph 처리 | CrewAI 처리 |
|---|---|---|
| `prompt_snippet` | 해당 Role 노드의 시스템 프롬프트에 append | `Agent`의 `backstory`/system 메시지에 append |
| `tool_constraints.deny` | 노드 함수에서 도구 바인딩 시 제외 | `Agent(tools=[...])`에서 제외 |
| `tool_constraints.allow_only` | 화이트리스트만 바인딩 | 동일 |
| `eval_check` | 그래프 후처리 노드 또는 L5 Evaluator | L5 Evaluator |
| `process` 류 (`require_reviewer` 등) | conditional edge 추가 | task 시퀀스에 reviewer 단계 삽입 |

### 7.5 Base Rule Set (시스템 기본 룰 — v0.1.1 초안)

> 모든 팀에 자동 적용. 사용자가 `enforcement=soft`로 완화할 수는 있어도(명시 동의 시) 임의 삭제는 불가.

| id | kind | enforcement | 요지 |
|---|---|---|---|
| `base.cite_sources` | behavioral | hard | 외부 정보는 출처를 명시한다 |
| `base.no_fabrication` | quality | hard | 사실/수치를 만들어내지 않는다, 모르면 모른다고 명시 |
| `base.schema_conformance` | quality | hard | 산출물은 Role의 `output_schema`를 만족해야 한다 |
| `base.reviewer_required` | process | hard | 최종 산출물은 자기 자신이 아닌 Role의 검수를 거친다 |
| `base.tool_allowlist` | tooling | hard | 명시된 ToolBinding 외 도구는 호출 금지 |
| `base.no_secret_leak` | safety | hard | 시크릿/키/PII를 로그·산출물에 남기지 않는다 |
| `base.bounded_runtime` | process | soft | 정해진 max_turns·예산을 초과하지 않는다 |
| `base.observability` | process | hard | 모든 도구 호출과 결정은 trace에 기록 |

> *(이 표는 합의용 초안이다. v0.2에서 ontology와 함께 확정.)*

### 7.6 사용자 룰 부여 방법 (UX)

사용자는 세 군데에 룰을 넣을 수 있다.

```yaml
# 1) 팀 전체에 부여
team_rules:
  - id: user.korean_only
    scope: team
    kind: communication
    statement: "모든 산출물과 내부 대화는 한국어로 진행한다."
    enforcement: hard
    compiles_to:
      prompt_snippet: "출력 언어는 한국어로 통일하세요."

# 2) 특정 Role에 부여
role_rules:
  researcher_01:
    - id: user.allowlist_domains
      scope: role
      target: researcher_01
      kind: tooling
      statement: "리서치는 .gov/.edu 도메인만 사용한다."
      enforcement: hard
      compiles_to:
        tool_constraints:
          allow_only_url_patterns: ["*.gov", "*.edu"]

# 3) Base 룰 완화 (명시 확인 필요)
base_overrides:
  - id: base.reviewer_required
    enforcement: soft           # hard → soft 로 완화
    rationale: "1인 작가 단편 글쓰기 팀이라 reviewer 비용이 과대"
```

### 7.7 가드레일 — 룰 시스템 자체의 안전장치
- **불완전 룰 거부**: `compiles_to`가 비어있는 룰은 L3에서 *advisory*로 통과시키되, 다음 단계 영향은 없다고 명시.
- **Base 룰 완화의 가시성**: Base 룰을 완화한 결과는 IR과 실행 로그 헤더에 *항상* 표시.
- **룰 폭주 방지**: 한 Role에 적용된 룰 수가 임계치를 넘으면 L3가 경고(시스템 프롬프트가 룰 더미가 되는 안티패턴 방지).
- **머지 결과 재현성**: 동일 입력으로 머지를 두 번 했을 때 byte-identical 결과를 내는지 단위 테스트로 보장.

### 7.8 예시 — 부록 A 시나리오에 룰을 얹으면

```yaml
# 시장 리포트 팀에 사용자가 추가한 룰
team_rules:
  - id: user.korean_only      (위 7.6 예시와 동일)
role_rules:
  researcher_01:
    - id: user.recent_sources_only
      kind: quality
      statement: "최근 24개월 이내 출처만 사용한다."
      enforcement: hard
      compiles_to:
        prompt_snippet: "참고 자료는 2024-05 이후 발행분만 사용하세요."
        eval_check: { name: source_recency, params: { months: 24 } }
```

→ L3 머지 후 reviewer role의 `prompt_snippet`에는 base.cite_sources + base.reviewer_required가 누적되고, researcher_01의 프롬프트는 한국어 + 최근 자료 한정 지시가 결합된다. Evaluator는 `source_recency` 체크를 자동 수행한다.

---

## 8. Team Purpose 및 멀티팀 구성

> 모든 팀은 **하나의 단일 목적(Team Purpose)**을 부여받고, 그 목적의 경계를 벗어나는 Role은 그 팀에 들어올 수 없다. 한 프로젝트가 여러 목적을 포괄하면 **다수의 팀**으로 분리되고, 팀 간 흐름은 상위 오케스트레이션(Mission)으로 관리한다.

### 8.1 설계 의도
- **응집도 우선**: 한 팀에 이질적인 역할(예: 자료수집 + 개발)을 섞으면 토론·검수·메모리 정책이 어그러진다. 목적을 묶는 단위가 팀.
- **재사용성 강화**: 목적이 같으면 팀 구조는 도메인이 달라도 유사하게 떨어진다 → Team Template Library 검색 키로 가장 강력한 신호가 목적이다.
- **책임 경계**: 팀 단위로 "다 됐는가/실패했는가"가 분명히 판정 가능해야 한다. 목적이 그 판정의 기준선이다.

### 8.2 Purpose Ontology (v0.1.1 초안)

기본 제공 목적은 다음 7가지이며, 사용자는 `custom_purpose`를 정의해 확장할 수 있다.

| id | 한국어 | 정의 | 전형적 산출물 |
|---|---|---|---|
| `research` | 자료수집 | 외부/내부 자료를 발굴·정제·축적 | 자료 묶음, 참조 DB |
| `analysis` | 분석 | 데이터·자료로부터 인사이트 도출 | 분석 리포트, 차트 |
| `planning` | 기획 | 목표·전략·로드맵 수립 | 기획서, OKR |
| `design` | 설계 | 시스템·UX·아키텍처 설계 | 설계 문서, 와이어프레임 |
| `development` | 개발 | 코드·시스템 구현 | 코드, 빌드 산출물 |
| `testing` | 테스트 | 검증·QA·성능 확인 | 테스트 리포트, 결함 목록 |
| `delivery` | 전달 | 산출물 패키징·문서화·인수인계 | 릴리스 노트, 사용 가이드 |

> ontology는 *closed set*으로 시작하되, `custom_purpose`는 라이브러리에 적재되어 향후 후보로 승격될 수 있다.

### 8.3 Capability ↔ Purpose 적격성(Eligibility) 매트릭스

각 capability는 어떤 Purpose에서 *허용/주의/금지* 인지 사전 정의된다(예시 일부).

| capability | research | analysis | planning | design | development | testing | delivery |
|---|---|---|---|---|---|---|---|
| `research_web` | ✅ | ✅ | ⚠️ | ⚠️ | 🚫 | 🚫 | 🚫 |
| `summarize_long_doc` | ✅ | ✅ | ✅ | ⚠️ | 🚫 | 🚫 | ✅ |
| `data_cleaning` | ✅ | ✅ | 🚫 | 🚫 | ⚠️ | ⚠️ | 🚫 |
| `code_python` | 🚫 | ⚠️(분석용) | 🚫 | 🚫 | ✅ | ✅ | 🚫 |
| `ui_wireframe` | 🚫 | 🚫 | ⚠️ | ✅ | ⚠️ | 🚫 | 🚫 |
| `unit_test_author` | 🚫 | 🚫 | 🚫 | 🚫 | ⚠️ | ✅ | 🚫 |
| `docs_authoring` | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |

범례: ✅ 허용 · ⚠️ 주의(상위 확인 필요) · 🚫 금지

**규칙**: L3는 한 팀 안에 🚫 표시된 capability를 가진 Role을 포함시키지 않는다. ⚠️ 는 사용자 확인 후 통과.

### 8.4 Team Blueprint의 Purpose 필드

`TeamBlueprint`는 단일 `purpose`를 가진다.

```yaml
TeamBlueprint:
  ...
  purpose:
    id: research | analysis | planning | design | development | testing | delivery | custom
    custom?:                       # id=custom일 때만
      name: string
      definition: string
    boundary_statement: string     # "이 팀은 ~만 한다, ~는 하지 않는다" (자연어)
    out_of_scope: [string]         # 명시적 비-범위
```

`boundary_statement`는 L4에서 모든 Role의 시스템 프롬프트 머리에 자동 삽입된다 — "**당신은 〈analysis〉팀의 일원이고, 이 팀은 X만 수행하며 Y는 하지 않습니다.**"

### 8.5 한 프로젝트 → 여러 팀: Mission 레이어

한 명세가 여러 목적을 동시에 요구하면 L3는 다음을 수행한다.

1. **Purpose Decomposition**: ProjectSpec → 필요한 Purpose 집합 추출.
   - 예: "동남아 결제 시장 분석 후 진입 전략 기획" → `{research, analysis, planning}`
2. **Team-per-Purpose 구성**: 각 Purpose마다 별도 TeamBlueprint 생성.
3. **Mission 작성**: 팀 간 의존성(어떤 팀의 산출물이 다음 팀의 입력인지)을 DAG로 묶는다.

```yaml
Mission:
  id: string
  project_ref: string
  teams: [TeamBlueprint]           # 각 팀은 단일 purpose
  flow:
    edges: [{ from: team_id, to: team_id, artifact_ref: string }]
  shared_artifacts: ArtifactStore  # 팀 간 공유 (read-only handoff)
  rules:                           # Mission 레벨 룰 (모든 팀에 전파)
    base_ref: string
    mission_rules: [Rule]
```

### 8.6 L3 변경점 (요약)
- 입력: `Capability Demand Vector` + `Task DAG`
- 새 절차:
  1. **Purpose 추출**: 각 Task의 산출물 종류로부터 `purpose` 라벨링 → 필요한 Purpose 집합.
  2. **Task → Team 그룹핑**: 같은 Purpose의 Task를 한 팀에 할당.
  3. **팀별 Role 구성**: §4.3의 절차를 *팀 단위*로 반복하되, **8.3 매트릭스를 강제 적용**.
  4. **Mission 작성**: 팀 간 핸드오프 DAG.
- 출력: `Mission` (단일 Purpose 프로젝트라면 teams 길이 = 1).

### 8.7 Purpose와 Policy의 상호작용
- Base Rule Set 일부는 *Purpose별 변형*을 가진다.
  - 예: `base.reviewer_required`는 `research`팀에서는 "fact-checker", `development`팀에서는 "code reviewer"로 컴파일된다.
- 사용자 룰도 `purpose=development인 팀에만` 같은 조건을 걸 수 있다(추후 v0.2에서 `applies_when` 표현 도입 검토).

### 8.8 가드 — "목적 이탈" 탐지
실행 중에도 팀이 자기 목적을 벗어나는 행위(예: research팀이 코드 작성 도구 호출)는 *런타임 가드*가 차단한다.
- L4 어댑터는 각 Role의 ToolBinding을 8.3 매트릭스로 필터링.
- L5 Evaluator는 trace에서 *out_of_scope 활동*이 발생했는지 체크(eval_check: `purpose_drift`).

### 8.9 예시 — 단일 프로젝트 → 3개 팀

명세: "동남아 결제 시장 리포트를 작성하고, 이를 바탕으로 진입 전략 기획서를 만든다."

```
Mission
├── Team A  purpose=research
│   ├── researcher_01 (research_web, summarize_long_doc, cite_management)
│   └── data_curator  (data_cleaning, source_validation)
│   handoff: research_pack.json
├── Team B  purpose=analysis
│   ├── market_analyst   (statistical_analysis, chart_authoring)
│   └── insight_reviewer (critique, fact_check)
│   handoff: analysis_report.md
└── Team C  purpose=planning
    ├── strategist  (strategy_drafting, swot, prioritization)
    └── reviewer    (expert_review)
    output: entry_strategy.docx
```

각 팀은 자기 목적의 boundary statement를 가지며, code_python·ui_wireframe 같은 capability는 어느 팀에도 포함되지 않는다(8.3 매트릭스 결과).

---

## 9. Harness 매핑 전략 — LangGraph vs CrewAI

> **결정 (D-006)**: v0.5 MVP까지 **LangGraph + CrewAI 두 어댑터만** 지원. v0.6에 *AutoGen*을 IR 중립성 stress test로 추가 검토.

두 프레임워크의 핵심 추상이 다르기 때문에, 동일한 Blueprint를 양쪽으로 깔끔히 떨어뜨리려면 매핑 규칙이 명확해야 한다.

### 9.1 추상 차이 비교

| 축 | LangGraph | CrewAI |
|---|---|---|
| 기본 단위 | Node (함수) + State (TypedDict) | Agent + Task |
| 연결 | 명시적 edge / conditional edge | Process(sequential, hierarchical) |
| 상태 공유 | 명시적 State 객체 | Agent context, shared memory |
| 제어 흐름 | 그래프 기반(분기·루프 자유) | 프로세스 기반(상대적으로 제한적) |
| 강점 | 복잡한 분기·인간 개입 | 빠른 팀 정의·역할 중심 사고 |

### 9.2 매핑 규칙(요약)

| Blueprint 요소 | LangGraph 매핑 | CrewAI 매핑 |
|---|---|---|
| Role | Node 함수 + 시스템 프롬프트 주입 | `Agent(role=..., goal=..., backstory=...)` |
| Topology=DAG | `add_edge` 그대로 1:1 | `Crew(process=sequential)` + task 의존성 |
| Topology=Hierarchical | conditional edge로 라우팅 | `process=hierarchical` + manager agent |
| Topology=Debate | 루프 + 종료 조건 노드 | 커스텀 Task 시퀀스(상대적으로 부자연스러움) |
| Shared memory | `State` 필드 | `Crew.memory=True` + 명시적 context |
| Termination | conditional edge → END | `max_iter` / task 완료 |

### 9.3 권장 디폴트
- **분기·루프·인간 개입이 많은 워크플로우** → LangGraph
- **역할 분담이 명확하고 선형/계층적 워크플로우** → CrewAI
- 모호하면 LangGraph (표현력이 더 넓음)

L3는 topology 종류를 보고 *권장 harness*를 함께 IR에 적어준다 (사용자 override 가능).

---

## 10. 실행 모델 & 문서 프로토콜

> 팀이 미션을 받아 실제 작업을 수행하는 단계의 시맨틱스를 정의한다. 핵심 원칙은 *문서가 유일한 핸드오프 통화*라는 것.

### 10.1 핵심 원칙
1. **모든 결과는 문서다 (Document-as-Currency)**: Agent가 Task를 수행한 결과는 반드시 **Work Document(WD)** 로 산출된다. 다음 Agent/팀은 *원본 LLM 대화 로그*가 아니라 *WD*를 입력으로 받는다.
2. **재실행은 새 버전을 만든다 (Versioned, Idempotent in ID)**: 같은 Task가 다시 수행되면 같은 `doc_id`로 새 `version`이 발행된다. 이전 버전은 `superseded`로 보존(감사 가능).
3. **모든 흐름은 그래프에 남는다 (Provenance by Default)**: 누가-무엇으로-어디로 의 관계는 자동으로 **Lineage Graph**에 누적된다.
4. **병렬은 기본 가정, 직렬은 의존성으로 강제 (Parallel by default)**: 의존 관계가 없는 Task는 동시에 실행될 수 있다고 본다.
5. **한 Agent가 여러 Task를 가질 수 있다 (Agent multiplicity)**: Role(=Agent)은 한 번에 여러 Task를 책임질 수 있고, 가능하면 병렬로, 아니면 순차로 처리한다.

### 10.2 Work Document 직렬화 — Hybrid (.wd.md)

> **결정 (D-010 / v0.1.5)**: WD는 **Frontmatter(YAML) + Markdown 본문** 하이브리드로 직렬화한다. 파일 확장자 `.wd.md`. 비교·근거는 부속 문서 `WD_Format_Comparison.md` 참조.

**구조**:
- **Frontmatter (YAML)** — 메타데이터 + 구조화된 복잡 데이터 (sources, options, risks, requirements, tests, results, defects, sign_off, artifacts, extras 등). `wd_v1_md.schema.json`(ajv draft 2020-12)으로 검증.
- **본문 (Markdown)** — H1(title) + blockquote(summary) + Purpose별 표준 H2 섹션(narrative + 단순 list). `wd_v1_md_body_sections.yaml`의 H2 헤더 정확 일치·비어있지 않음 강제.

**파일 골격**:
```markdown
---
doc_id: research_pack_sea_payment
version: 1
status: final
created_at: 2026-05-21T09:00:00Z
updated_at: 2026-05-21T09:30:00Z
producer:
  mission_id: m_sea_payment_2026q3
  team_id: team_research
  role_id: researcher_01
  task_id: task_a4
consumers: [task_b1]
inputs: []
purpose: research
sources:
  - title: ...
    url: ...
rules_applied: [base.cite_sources, base.no_fabrication, base.schema_conformance]
schema_ref: wd_v1_md.schema.json
hash: a1b2...
---

# 동남아 결제 시장 1차 리서치 팩

> 베트남·인도네시아·태국·필리핀 결제 시장의 규제·점유율·사용 행태를 1차 자료 위주로 정리.

## Scope
...

## Methodology
...

## Findings
- ...

## Gaps
- ...
```

**Frontmatter 필수 필드**: `doc_id, version, status, created_at, updated_at, producer, purpose, hash`. Purpose별로 다음이 추가 필수:
- `research` → `sources`
- `planning` → `options, risks`
- `design` → `requirements`
- `development` → `tests`
- `testing` → `results, defects, sign_off`
- `analysis, delivery` → (Purpose별 추가 없음)

**Frontmatter 선택 필드**: `mission_id`(producer 내), `consumers`, `inputs`, `artifacts`, `extras`, `rules_applied`, `schema_ref`, `notes`.

**구조화 vs 본문 배치 규칙**: 스칼라/단순 리스트(string, [string])는 본문 H2, 복합 객체(object, [object])는 frontmatter. 이로써 사람·LLM이 읽기 좋은 본문과 프로그램이 쿼리하기 좋은 메타가 한 파일 안에서 공존한다.

#### 10.2.1 표준 섹션 (강제, Hybrid 기준)

> **결정 (D-001 / D-010)**: Purpose별 표준 섹션은 **강제**. 본문 H2 헤더는 *정확 일치(Title Case, case-sensitive)*. 일부 항목은 frontmatter, 일부는 본문에 배치(§10.2 규칙).

| Purpose | Frontmatter (구조화) | Body H2 (narrative + 리스트) |
|---|---|---|
| `research` | `sources` | Scope, Methodology, Findings(list ≥1), Gaps(list ≥0) |
| `analysis` | (없음) | Data Summary, Methods, Insights(list ≥1), Caveats(list ≥0) |
| `planning` | `options, risks` | Goals(list ≥1), Recommendation |
| `design` | `requirements` | Options(list ≥1), Chosen Design, Trade-offs(list ≥1) |
| `development` | `tests` | Scope, Implementation Notes, Known Issues(list ≥0) |
| `testing` | `results, defects, sign_off` | Test Plan |
| `delivery` | (없음) | Overview, Usage, Release Notes |

**검증 규칙** (validate_wd_md.cjs 구현):
- Frontmatter는 `wd_v1_md.schema.json` (ajv 2020-12)을 통과.
- 본문 첫 줄에 H1(=title), 직후 blockquote(=summary, 빈 줄 허용 안 됨).
- 표의 Body H2 헤더가 *모두 존재*하고 *본문이 비어 있지 않음*.
- 헤더 이름 case-sensitive 정확 일치. `Finding` ≠ `Findings`.
- 본 표 외의 추가 H2는 **Extra WD 절차(§10.2.2)** 를 따라야 함 — 그렇지 않으면 경고(warn) 발생.

**비고**: `custom_purpose`를 쓰는 팀은 그 custom_purpose의 *frontmatter 필수 필드 + body H2 목록*을 동반 제출해야 하며, 이는 Team Template Library에 등록된다.

#### 10.2.2 Extra WD — 예외적 추가/대체 절차

> 표준 스키마로 표현 불가능한 산출이 *예외적으로* 필요할 때만 허용. 일반화·남용 방지.

**허용 사례 예**: 자유 형식의 *의사결정 회의록*, 멀티모달 *디자인 보드*, 비정형 *데이터 덤프*. 표준 섹션으로 우겨 넣으면 의미가 손상될 때.

**메커니즘 — `extras` (frontmatter 블록)** (D-009 enum 적용, Hybrid 기준):
```yaml
# .wd.md frontmatter 일부
extras:
  enabled: true
  rationale: "..."                  # 왜 표준만으로 부족한가 (≥10자, 필수)
  items:
    - id: extra_meeting_2026q3
      kind: meeting_notes            # 회의·결정 회의록
          # | design_board           # 와이어프레임/무드보드/아키텍처 보드
          # | raw_dataset            # 정제 전 원시 데이터 묶음
          # | decision_log           # 단발성 결정·트레이드오프 기록
          # | ad_hoc                 # 위 4개에 안 맞는 진짜 예외
      schema_ref: "..."              # 선택. 직접 정의한 mini-schema
      body: { ... }                  # 선택. 자유 구조 허용
  approved_by:                       # 누가 예외를 승인했나 (≥1 채워야 함)
    role_id: team_leader_01          # team leader role
    # user_confirm: true             # 또는 사용자 사전 확인
```
본문 측면에서 비표준 H2는 *경고*로 표시되며, Extras 절차로 정당화되어야 한다.

**프로세스 — Extra WD가 발행되려면**:
1. **요청**: Task가 자기 출력에 `extras`를 포함하려면 Role의 `output_schema`에 `allow_extras: true`가 명시되어 있어야 한다.
2. **합리화 필수**: `rationale`이 비어 있으면 발행 거부.
3. **승인**: 다음 중 하나가 충족돼야 한다.
   - 팀 leader Role의 명시적 승인(`approved_by.role_id`)
   - `user_confirm: true` (사용자가 사전 동의)
4. **표준 섹션은 여전히 필수**: `extras`는 *대체*가 아니라 *추가*다. 표준 섹션은 빈 placeholder라도 채워야 한다 — 표준만 보고도 흐름은 따라갈 수 있어야 한다.
5. **감사 표시**: `extras.enabled=true`인 WD는 Run Report에서 *별도 아이콘*으로 표시되어 사후 점검이 쉽게 한다.

**가드**:
- 한 팀 내 Extra WD 비율이 임계(예: 20%)를 넘으면 L3가 *Purpose Ontology 또는 표준 섹션을 확장할 시점*이라고 경고 — 표준이 현실을 못 담고 있다는 신호.
- **승격 임계 (D-009)**: 동일 `kind`가 *최근 30일 / 10팀 이상* 에서 사용되면 자동으로 *표준 섹션 승격 후보*로 큐에 추가. 사용자 검토 후 표준 편입(편입 시 ontology 버전 +1).

L4 어댑터는 표준 섹션과 `extras`를 분리해 컴파일한다(표준은 검증·평가 대상, extras는 메타데이터로만 통과).

#### 10.2.3 Canonical Form (hash 결정성)

> Hybrid 포맷에서 `hash`는 다음 정규화 절차의 SHA-256.

**Frontmatter 정규화**:
- YAML 키를 알파벳 순으로 재배치한 뒤 재직렬화.
- 스칼라 인용을 일관(문자열은 더블 쿼트).
- 줄 끝 LF, 트레일링 공백 제거.

**Body 정규화**:
- 줄 끝을 LF로 통일.
- 각 줄의 트레일링 공백 제거.
- 3줄 이상 연속 빈 줄은 2줄로 축약.
- 파일 처음·끝의 공백 제거.

**해시 입력**: `canonical_frontmatter + "\n---BODY---\n" + canonical_body` → SHA-256 → `hash` 필드.

→ 정규화 결과가 동일하면 hash 동일 → §10.6.3 해시 단축이 적용되어 downstream stale cascade가 생략된다.

### 10.3 Execution Plan — Task DAG에서 실행 가능한 계획으로

L3가 만든 Task DAG는 *논리적 의존성*만 표현한다. Executor는 이를 **Execution Plan**으로 변환한다.

```yaml
ExecutionPlan:
  mission_ref: string
  tasks:                           # 평탄화된 task 목록
    - id: task_id
      team_id: string
      role_id: string              # 어떤 Role(=Agent)이 수행하는가
      description: string
      inputs:  [{ doc_id: ..., min_version?: int }]
      outputs: [{ doc_id: ..., kind: ... }]
      depends_on: [task_id]        # 완료 후에만 시작 가능
      idempotency_key: string      # 동일 입력이면 결과 재사용 후보
  schedule:
    waves: [[task_id]]             # wave N의 모든 task는 동시에 실행 가능
                                   # wave N+1은 N의 모든 outputs WD가 final이 된 후 시작
  agent_workloads:                 # 같은 role_id에 여러 task가 묶일 수 있음
    <role_id>:
      tasks: [task_id]
      execution: parallel | serial # 그 Agent가 자기 task들을 어떻게 처리할지
      max_concurrency: int
```

**Wave 계산(병렬화 분석)**: 의존성 그래프를 위상정렬하고, depth가 같은 노드들을 같은 wave로 묶는다 + Rule이나 자원 한도(예: API 토큰 RPM)로 추가 제약을 가한다.

### 10.4 Agent의 다중 Task 처리

한 Role(=논리적 Agent)에 여러 Task가 할당되면 다음 절차로 *병렬 여부를 결정*한다:

1. **충돌 검사**: 두 task가 *같은 공유 메모리 슬롯* 또는 *같은 도구 세션*을 변경하면 직렬화.
2. **무상태성 검사**: Role의 `memory_policy.scope == private` 이고 task 간 상태 의존 없으면 병렬화 후보.
3. **자원 검사**: Role에 묶인 도구의 RPM/동시성 한도가 허용하는지.
4. **모델 콜 한도**: Agent당 동시 LLM 호출 수 한도(기본 1, override 가능).
5. **결정**: 위 조건을 모두 통과하면 `execution: parallel, max_concurrency: K`, 아니면 `serial`.

> **언어 정리**: "Agent"라는 단어가 *역할 정의(Role)* 와 *그 Role이 실행되는 인스턴스* 양쪽에서 쓰인다. Execution Plan에서는 후자를 `agent_instance`라고 부르고, 동일 Role에 대해 여러 instance가 떠 병렬 처리할 수 있다.

### 10.5 Lineage Graph (생산–소비 그래프)

모든 실행은 이 그래프에 자동 누적된다. 노드 3종, 엣지 3종.

```
Nodes:
  - AgentInstance  (role_id, instance_id)
  - TaskRun        (task_id, run_id, started_at, ended_at, status)
  - WorkDocument   (doc_id, version)

Edges:
  - PERFORMED_BY   TaskRun → AgentInstance
  - PRODUCED       TaskRun → WorkDocument    (해당 run이 발행한 문서)
  - CONSUMED       TaskRun ← WorkDocument    (해당 run이 입력으로 본 문서)
```

이 그래프 하나로 다음 질문에 답한다:
- "최종 산출물 X는 어떤 문서들의 누적인가?" → X에서 CONSUMED 역방향으로 BFS.
- "Agent Y는 무엇을 했고 누구에게 전달했나?" → Y의 PERFORMED_BY 역방향 → PRODUCED → CONSUMED 다운스트림.
- "문서 D가 갱신되면 어느 task가 stale 되는가?" → D의 모든 후속 CONSUMED 엣지.

**저장 (D-004)**: **SQLite** append-only 테이블. 6개 테이블 — `TaskRun`, `AgentInstance`, `WorkDocument`, `PerformedBy`, `Produced`, `Consumed`. 그래프 traversal은 SQL recursive CTE로 커버. 그래프 DB 도입은 *규모와 쿼리 패턴이 명확해진 v0.6 이후* 재검토.

### 10.6 재실행 시맨틱스 (Re-execution)

**원칙**: "작업이 재수행되면 문서도 항상 업데이트된다" — 단, 새 *버전*으로 발행되고 이전 버전은 보존된다.

#### 10.6.1 단일 Task 재실행
1. 새 `TaskRun`을 시작 (`run_id` 새로 발급, `task_id`는 동일).
2. 같은 `doc_id`로 새 `version = old + 1` 의 WD 발행.
3. 직전 final 버전은 `status: superseded`로 표시(삭제하지 않음).
4. Lineage Graph에 새 PRODUCED 엣지가 추가됨(이전 엣지는 그대로 유지 → 히스토리 보존).

#### 10.6.2 Stale 전파

> **결정 (v0.1.3)**: 디폴트 모드는 **`auto-cascade`**.

재실행 결과 WD의 `hash`가 변하면 그 문서를 CONSUMED한 모든 downstream task가 **stale**로 마킹되고, *기본적으로 자동 재실행* 된다.

**모드 (Mission/Team 수준에서 override 가능)**:
- **`auto-cascade`** *(default)*: stale된 모든 downstream task를 자동 재실행. 아래 가드를 따른다.
- `manual`: 사용자에게 알리고 어떤 downstream을 재실행할지 선택하게 한다.
- `freeze`: stale 마킹만 하고 재실행하지 않음(스냅샷 모드).

**`auto-cascade`의 안전 가드 (기본값)**:
1. **깊이 상한** `max_cascade_depth: 5` — 한 트리거로 인한 연쇄 재실행 깊이가 5단계를 넘으면 일시정지하고 사용자 확인.
2. **팀 경계 확인** `cross_team: confirm` — 같은 팀 내 cascade는 자동, *팀 경계를 넘는* cascade는 사용자 확인을 받는다(예산·시간 영향이 크기 때문).
3. **버전 폭발 디바운스** — 같은 doc_id에 단시간 N회(`debounce_threshold: 3`) 트리거되면 묶어서 1회만 실행.
4. **해시 단축**(§10.6.3) — 재실행 결과 해시가 동일하면 downstream cascade 중단.
5. **예산 상한** `cost_cap_per_cascade` — Mission 단위 토큰/시간 예산. 초과 시 일시정지·사용자 확인.
6. **루프 감지** — Lineage Graph에서 *re-entry 사이클*이 감지되면 즉시 중단하고 오류 보고.

**override 표현 (Mission/Team 수준)**:
```yaml
Mission.execution_policy:
  stale_propagation:
    mode: auto-cascade            # default. manual | freeze 로 변경 가능
    max_cascade_depth: 5
    cross_team: confirm           # confirm | auto | block
    cost_cap_per_cascade: { tokens: 100_000, minutes: 30 }
```

**감사**: 모든 cascade 이벤트(트리거 task, 영향받은 task 목록, 모드 결정 사유)는 Lineage Graph에 *append-only* 로 기록되어 Run Report에 노출된다.

#### 10.6.3 해시 단축 (Hash Short-circuit)
WD `hash`가 이전 버전과 동일하면 → 새 버전을 발행하지 않고 *기존 버전을 그대로 가리키게* 한다(unchanged). downstream stale 전파도 생략. 이는 *결정론적 task*(예: 동일 입력으로 동일 요약 생성)에 효과적.

#### 10.6.4 실패와 부분 재실행
TaskRun이 실패하면 WD는 `status: failed`로 보관 + 메시지·trace 포함. 재실행은 동일 절차로 진행되고, lineage에는 *실패 run도 남는다*(왜 실패했는지 추적 가능).

### 10.7 팀 간 핸드오프 (Inter-team Document Bus)

§8.5 Mission의 팀 간 화살표는 모두 **WD 참조**다.

```yaml
Mission.flow.edges:
  - from: team_A
    to:   team_B
    artifact_ref: doc_id_of_research_pack    # WD 식별자
    handoff_kind: read_only | mutable
    required_status: final                   # team_B는 final만 받음
```

- **read_only**: team_B는 그 WD를 *입력*으로만 본다. 수정 불가. 새 발견은 자기 팀의 새 WD로 만든다.
- **mutable**: 드물지만 허용. 이 경우 새 버전을 *원본 doc_id에 대해* 발행한다(원본 팀의 lineage에도 기록).

### 10.8 추적성과 감사 (Trace & Audit)

모든 프로젝트는 **Run Report**가 자동 생성된다.

**디폴트 보기 (D-008)** — 일반 사용자용:
- Mission/Team 구성도
- TaskRun 타임라인 (**Gantt**)
- WD **산출 트리** (final/superseded 표시, 클릭 시 상세 패널)
- Rule 위반·Purpose drift·재실행 이벤트 목록

**고급 보기** (토글) — 디버깅·감사용:
- **Lineage Graph 노드-엣지 시각화** (AgentInstance / TaskRun / WorkDocument 3종 노드, PERFORMED_BY / PRODUCED / CONSUMED 3종 엣지)
- 그래프 쿼리/검색 (예: "이 final WD까지의 조상 모두 펼치기")

→ 사용자는 "어떤 Agent가 무엇을 했고 그 결과가 어디로 흘러갔는지"를 한 화면에서 추적할 수 있다.

### 10.9 Harness 매핑 메모

§9의 어댑터들이 §10 요소를 어떻게 다루는지(요약):

| 요소 | LangGraph | CrewAI |
|---|---|---|
| Task → 노드 매핑 | 1 Task = 1 Node | 1 Task = 1 `Task(agent=...)` |
| 병렬 Wave | `add_parallel_branch` / Send API | `Process.hierarchical`은 제한적, 순차 wave가 기본 |
| WD 저장 | 후처리 노드에서 표준 WD로 저장 | task의 `output_pydantic`을 WD로 변환 |
| Stale 전파 | conditional edge로 재진입 | 외부 Executor가 새 Crew를 트리거 |
| Lineage 기록 | callback handler | event listener |

> 두 어댑터 모두 *WD 저장과 Lineage 기록은 어댑터의 책임이지 LLM의 책임이 아니다*. 이 분리가 양쪽 harness에서 일관된 시맨틱스를 보장한다.

### 10.10 가드 — 실행 모델의 안전장치
- **버전 누락 금지**: WD가 발행되지 않은 채 종료한 TaskRun은 자동 `failed` 처리.
- **표준 섹션 검증**: WD 발행 전 §10.2.1 필수 섹션을 검사. 미충족 시 발행 거부(→ `failed`로 마킹, 재시도 트리거).
- **Extra WD 남용 방지**: `content.extras.enabled=true`인 WD는 `rationale` + 승인 필드가 채워졌는지 검사. 팀별 Extra WD 비율이 임계 초과 시 L3에 경고(§10.2.2).
- **고아 문서 금지**: 어느 TaskRun에도 매달리지 않은 WD가 생기면 경고(보통 어댑터 버그).
- **무한 cascade 차단**: auto-cascade 깊이/횟수 상한·예산 상한·루프 감지(§10.6.2). 초과 시 사용자 확인 요청.
- **버전 폭발 차단**: 같은 doc_id에 단시간 N회 이상 새 버전 생성 시 잠시 디바운스(보통 사용자 반복 클릭 방지).

---

## 11. 산출물 기반 재구성 (피드백 루프)

> "작업 결과물을 이용해서 Agent 팀을 구성할 수 있다"는 요구사항을 구현하는 메커니즘.

### 11.1 두 가지 입력 경로
1. **명세 우선(forward)**: ProjectSpec → Team
2. **산출물 우선(reverse)**: 기존 Artifact → 그 산출물을 *재생산할 수 있는* Team 역추론

### 11.2 산출물 → 팀 역추론(L2의 변형)
- 산출물의 *구조*를 분석한다(예: 보고서면 섹션 구조, 코드면 모듈 구조, 디자인이면 컴포넌트 트리).
- 각 부분을 만들 때 어떤 capability가 동원되어야 하는지 추정 → Capability Demand Vector 생성.
- 이후 L3 ~ L5는 동일.

### 11.3 Team Template Library
산출물·블루프린트·평가가 묶인 레코드:

```yaml
TeamTemplate:
  id: string
  domain_tags: [string]
  blueprint: TeamBlueprint
  exemplar_artifact_ref: string
  eval:
    quality: 0..1
    cost:    number
    duration: number
  notes: string                    # 사후 분석(어디가 잘 됐고 어디가 약했나)
```

L3는 새 프로젝트가 들어오면 이 라이브러리를 먼저 조회한다(`domain_tags` 일치 → `capability vector` 코사인 유사도 → top-K). 적합한 게 있으면 그것을 *시작점*으로 삼아 차이만 수정한다.

**저장소 (D-004)**: 메타데이터·블루프린트는 **SQLite** (JSON 컬럼 + 인덱스). semantic 검색은 별도 **벡터 인덱스(FAISS/Chroma)** 부착. 두 저장소는 한 운영 단위로 다룬다(백업·이식 단순화). 그래프 DB 도입은 v0.6+ 재검토.

### 11.4 학습 신호의 위계
1. **사용자 평가**(최우선): "이 팀, 이 산출물 좋음/별로"
2. **자동 평가**: LLM-as-judge, 스키마 충족도, 단위 테스트 통과율 등
3. **운영 메트릭**: 토큰/시간/실패율

이 세 신호를 한 점수로 합치지 말고 분리 저장해, L3가 사용자의 "지금 가중치(빠른 게 우선? 품질이 우선?)"에 맞춰 검색하도록 한다.

---

## 12. 위험·결정사항·열린 질문

### 12.1 주요 위험
- **L2 환각**: 명세에 없는 capability를 만들어 넣을 수 있음. 대응: capability ontology를 *closed set*으로 강제하고, ontology 밖 후보는 사용자 승인 후 추가.
- **L4 lock-in 회피의 실패**: 어댑터가 결국 한쪽 harness 추상에 과적합될 위험. 대응: 두 어댑터를 *동시에* 1차 구현해서 IR이 진짜 중립인지 검증.
- **Template 오염**: 나쁜 산출물이 라이브러리에 들어가 후속 팀에 악영향. 대응: 임계치 이하 eval은 보관은 하되 검색 후보에서 제외.

### 12.2 의도적인 비-자동화
- **종료 조건**과 **인간 검수 지점**은 자동 결정하되, 1차 버전은 사용자 confirm을 항상 받는다. 완전 자율은 v0.3 이후.

### 12.3 열린 질문

> v0.1.4 시점 기준 **모두 해소됨**. 새 질문이 v0.2 작성 중 식별되면 이 절에 추가한다.

(현재 비어 있음)

### 12.4 결정 기록 (Decision Log)

| 번호 | 결정 | 일자 | 비고 |
|---|---|---|---|
| D-001 | WD `content.sections`는 Purpose별 표준 스키마를 **강제**한다. 예외는 §10.2.2 **Extra WD** 절차로만 허용 | 2026-05-21 | v0.1.3. 사용자 결정 |
| D-002 | Stale cascade 디폴트는 **`auto-cascade`** (가드: depth≤5, 팀 경계 confirm, 예산·디바운스·루프 감지) | 2026-05-21 | v0.1.3. 사용자 결정 |
| D-003 | Capability Ontology = **하이브리드**. 자체 코어 capability 30개(closed set) + Claude Skills marketplace에 대한 *다대다 매핑* 으로 확장. 도메인 신규 capability는 사용자 승인 후 매핑 테이블에 등록 | 2026-05-21 | v0.1.4. §4.2, §8.3 |
| D-004 | Template Library / Lineage Graph **저장소 = SQLite 통일**. Library의 semantic 검색은 별도 벡터 인덱스(FAISS/Chroma) 부착. 그래프 DB 도입은 v0.6+ 재검토 | 2026-05-21 | v0.1.4. §10.5, §11.3 |
| D-005 | Role 시스템 프롬프트 추상화 = **중간(6~8개 표준 변수)**. 표준 변수: `{purpose_boundary}`, `{rules_block}`, `{role_responsibility}`, `{tools_summary}`, `{output_schema_summary}`, `{handoff_context}` (필요시 +2개) | 2026-05-21 | v0.1.4. §5 |
| D-006 | 추가 Harness = **v0.5까지 LangGraph + CrewAI 두 어댑터만**. v0.6에 AutoGen을 *IR 중립성 stress test* 로 검토 | 2026-05-21 | v0.1.4. §9, §13 |
| D-007 | Evaluator = **별도 Judge Role(들)로 분리**. 평가 종류별로 `quality_judge`, `citation_judge`, `rule_judge` 등으로 분화 가능. self-judge bias 회피 위해 작업 Role과 컨텍스트 분리 | 2026-05-21 | v0.1.4. §4.5, §11.4 |
| D-008 | Lineage UX = **디폴트 Gantt + 산출 트리 (표준)**. "고급 보기" 토글에서 Lineage Graph 노드-엣지 시각화 + 검색 노출 | 2026-05-21 | v0.1.4. §10.8 |
| D-009 | Extra WD `kind` 초기 enum = **5개** (`meeting_notes`, `design_board`, `raw_dataset`, `decision_log`, `ad_hoc`). 표준 섹션 승격 임계 = **30일 / 10팀** (동일 kind가 최근 30일 내 10팀 이상에서 사용되면 자동 승격 후보, 사용자 검토 후 표준 편입) | 2026-05-21 | v0.1.4. §10.2.2 |
| D-010 | WD 직렬화 포맷 = **Frontmatter(YAML) + Markdown 본문 하이브리드 (`.wd.md`)**. 구조화 복합 데이터는 frontmatter, 서술/단순 리스트는 본문 H2. 검증력은 ajv(frontmatter) + 본문 H2 정확 일치(case-sensitive)로 동등 보존. Canonical form 정의로 hash 결정성 유지 | 2026-05-21 | v0.1.5. §10.2, §10.2.1, §10.2.3 |

---

## 13. v0.1 → v0.2 진행 계획

| 단계 | 산출물 | 목적 |
|---|---|---|
| v0.1.4 (현재) | 본 개념 설계 + Policy·Purpose·Execution/Document 모델 + 모든 v0.2 결정 확정 (D-001~D-009) | 구조·용어·계약 합의 완료 |
| v0.2 | 상세 설계 + 핵심 모듈 인터페이스: 코어 Capability 30개 ontology 확정 + Claude Skills 매핑 + Capability×Purpose 매트릭스 + Base Rule Set + Work Document v1 스키마 + **SQLite 스키마(Library 7테이블 + Lineage 6테이블)** + Judge Role 카탈로그 | IR 스키마 확정, 어댑터 인터페이스 명세 |
| v0.3 | LangGraph 어댑터 PoC (단일 Purpose 팀) + WD 발행 + Lineage 기록 + 디폴트 Gantt+트리 Run Report | end-to-end 단방향 흐름 작동 |
| v0.4 | CrewAI 어댑터 + Template Library 검색(벡터 인덱스) + Mission(멀티팀) 핸드오프 + 병렬 wave 디스패처 | 다중 harness·다중 팀, 재사용 입증 |
| v0.5 | Judge Role 기반 평가 루프 + 룰 위반/Purpose drift 가드 + auto-cascade 재실행 + 고급 Lineage Graph 뷰 | 실사용 가능 MVP |
| v0.6 | **AutoGen 어댑터** (IR 중립성 stress test) + 그래프 DB 도입 재검토 + Extra WD → 표준 섹션 승격 사이클 첫 가동 | 다중 추상 검증, 확장 |

---

## 부록 A — 예시 시나리오

### A.1 입력 명세 (요약)
> "2026 Q3 시장 진입을 위해 동남아 결제 시장 리포트를 작성하라. 30페이지 내외, 한국어, 출처 명시 필수, 5/30까지."

### A.2 L2 산출
- Capability: `research_web (required)`, `summarize_long_doc (required)`, `cite_management (required)`, `write_long_doc (required)`, `expert_review (required)`, `code_python (not_needed)`
- Task DAG: `survey → cluster_findings → draft → cite_check → expert_review → final`

### A.3 L3 산출 (요약 Blueprint)
- 필요 Purpose 집합: `{research, analysis, delivery}` → Mission으로 3개 팀 구성
  - Team A (purpose=`research`): Researcher×2 + Citation Checker
  - Team B (purpose=`analysis`): Market Analyst + Insight Reviewer
  - Team C (purpose=`delivery`): Lead Editor + Reviewer (최종 보고서 패키징)
- 각 팀 내부 Topology: **Hierarchical**
- 권장 harness: **CrewAI** (선형 + 계층 + 역할 분담이 명확)

### A.4 L4
- CrewAI 어댑터가 팀별 Crew를 각각 생성하고, Mission의 핸드오프 DAG에 따라 Team A의 산출물(`research_pack`)이 Team B에, Team B의 분석 결과가 Team C에 read-only로 전달되도록 컴파일.
- 각 Role의 시스템 프롬프트 머리에 자기 팀의 `boundary_statement`가 자동 삽입됨.

### A.5 L5 — 실행 흐름 (문서 중심)

Execution Plan 요약(일부):

```
Wave 1 (병렬, Team A):
  - task_a1  researcher_01   → WD: research_pack.v1 (sources_sea_payment)
  - task_a2  researcher_01   → WD: research_pack.v1 (sources_regulators)
                            ※ 같은 role에 두 task — agent_workloads.parallel
  - task_a3  data_curator     → WD: cleaned_dataset.v1

Wave 2 (Team A 내부):
  - task_a4  citation_checker → WD: research_pack.v1 (final, sections 통합)

[Inter-team handoff: research_pack.v1 → Team B]

Wave 3 (병렬, Team B):
  - task_b1  market_analyst   → WD: analysis_report.v1
  - task_b2  insight_reviewer → 대기 (depends_on: task_b1)

Wave 4:
  - task_b2  insight_reviewer → WD: analysis_report.v2 (검수 반영)

[Inter-team handoff: analysis_report.v2 → Team C]

Wave 5 (Team C):
  - task_c1  strategist → WD: entry_strategy.v1
  - task_c2  reviewer    → WD: entry_strategy.v2 (final)
```

### A.6 Lineage Graph 일부
```
research_pack.v1     ──PRODUCED──    TaskRun(task_a4)
research_pack.v1     ──CONSUMED→    TaskRun(task_b1)
analysis_report.v2   ──PRODUCED──    TaskRun(task_b2)
analysis_report.v2   ──CONSUMED→    TaskRun(task_c1)
entry_strategy.v2    ──PRODUCED──    TaskRun(task_c2)   [final]
```

### A.7 재실행 시나리오
- 사용자가 "최신 통계로 다시 분석해줘"라고 요청 → Executor가 `task_a1` 재실행.
- `research_pack`의 새 sources 섹션 해시가 바뀜 → `research_pack.v2` 발행, v1은 `superseded`.
- 다운스트림 stale 마킹: `task_a4 → task_b1 → task_b2 → task_c1 → task_c2`.
- 디폴트 정책 `auto-cascade` (가드 자동 적용) → 같은 팀 내(Team A 후속)는 즉시 자동 재실행, *팀 경계*(A→B, B→C)는 `cross_team: confirm` 가드에 따라 사용자 확인 1회 후 자동 진행 → `analysis_report.v3`, `entry_strategy.v3` 발행.
- 만약 `task_a3`(data cleaning)의 결과가 해시 동일이라면 → 새 버전 미발행, downstream stale 전파 없음(해시 단축).

### A.8 평가 및 환원
- Run Report 자동 생성: Gantt, WD 트리, Lineage 시각화.
- Evaluator: 산출물 PDF + WD `rules_applied` 검사·자동 품질 점수 0.78 → Template Library에 `purpose=research/analysis/delivery`, `domain_tags=[fintech, sea, market_report]`로 저장.
- 다음에 "라틴아메리카 결제 리포트" 명세가 들어오면 → Mission 구조 + 팀별 Blueprint를 fork해서 region 관련 role/지시만 갈아끼움.

---

*문서 끝. 피드백은 v0.2 작성 전에 반영합니다.*
