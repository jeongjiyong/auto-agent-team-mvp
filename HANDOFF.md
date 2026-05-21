# 핸드오프 — Agent 팀 자동 구성 시스템

> **목적**: 이 프로젝트를 이어받는 사람(또는 미래의 당신)을 위해 *지금까지 만들어진 것*과 *그것의 정직한 상태*를 정리한 문서.
>
> **시점**: 2026-05-21
> **현재 위치**: 설계 + 데이터 모델/검증 도구 완성, PoC 데모 골격 동작. **운영 가능한 구현은 아직 아님.**
>
> **이어서 읽을 문서**: `Next_Steps_Plan.md` (v0.6 PoC → v1.0 운영 전환 계획)

---

## 1. 한 페이지로 본 현재 상태

```
[설계 단계]                  [상세 설계 단계]              [구현 PoC 단계]
v0.1.0 → v0.1.5              v0.2 Wave 1~3                  v0.3 → v0.4 → v0.5 → v0.6
─────────────                ──────────────                  ────────────────────────
✅ 아키텍처 합의             ✅ 8개 산출 (DoD 통과)         ⚠️ 데모 골격 (실 LLM/harness 없음)
✅ 결정 D-001~D-010          ✅ JSON Schema·SQLite·YAML     ✅ 시스템 의미 결정성 검증
✅ 부록 A 시나리오           ✅ 검증 스크립트 (실 코드)      ❌ 진짜 보고서 생성된 적 없음
```

**한 문장**: "설계는 합의 완료, 데이터 모델과 검증 도구는 실 운영 코드, 시스템적 결정성은 입증, 하지만 실 LLM과 실 harness 라이브러리는 아직 통합 안 됨."

---

## 2. 산출물 인벤토리 — 실 운영 가능 vs 데모

각 파일이 "그대로 운영에 쓸 수 있는지"를 명시.

### 2.1 실 운영 그대로 가능 (그대로 쓰임)

| 파일 | 역할 | 상태 |
|---|---|---|
| `Agent_Team_Auto_Composition_Design_v0.1.md` | v0.1.5 본 설계 (아키텍처·계약·결정 10건) | ✅ 운영 가능 |
| `Decisions_v0.2_Discussion.md` | 결정 D-003~D-009 근거 아카이브 | ✅ 운영 가능 |
| `Project_Plan_v0.2_and_Beyond.md` | v0.2~v0.6 단계 계획 (참고용) | ✅ 운영 가능 |
| `v0.2/core_capabilities.yaml` | Core Capability 30개 ontology | ✅ 운영 가능 |
| `v0.2/base_rules.yaml` | Base Rule Set 8개 (compiles_to까지 채움) | ✅ 운영 가능 |
| `v0.2/wd_v1_md.schema.json` | WD `.wd.md` frontmatter JSON Schema | ✅ 운영 가능 |
| `v0.2/wd_v1_md_body_sections.yaml` | WD 본문 H2 섹션 규칙 + canonical form 정의 | ✅ 운영 가능 |
| `v0.2/wd_examples/*.wd.md` | 7 positive + 3 negative 예제 (스키마 검증용) | ✅ 운영 가능 |
| `v0.2/validate_wd_md.cjs` | Node 검증 스크립트 (ajv + gray-matter) | ✅ 운영 가능 |
| `v0.2/capability_skill_map.yaml` | Capability ↔ Skills 매핑 (90% 커버) | ✅ 운영 가능 |
| `v0.2/capability_purpose_matrix.csv` / `.md` | 30×7 적격성 매트릭스 | ✅ 운영 가능 |
| `v0.2/schema_library.sql` / `schema_lineage.sql` | SQLite 13테이블 DDL | ✅ 운영 가능 |
| `v0.2/smoke_test_sqlite.py` | DDL 스모크 테스트 (실 SQLite 사용) | ✅ 운영 가능 |
| `v0.2/judge_roles.yaml` | Judge Role 3종 카탈로그 | ✅ 운영 가능 |
| `v0.2/adapter_spec.md` | 어댑터 인터페이스 명세 (계약 문서) | ✅ 운영 가능 |
| `v0.3+/runtime/types.py` | IR Python 데이터클래스 | ✅ 운영 가능 |
| `v0.3+/runtime/canonical.py` | Canonical form + SHA-256 hash | ✅ 운영 가능 |
| `v0.3+/runtime/lineage.py` | SQLite Lineage Store (실 동작) | ✅ 운영 가능 |
| `v0.3+/runtime/validation.py` | WD 검증 (jsonschema + 정규식) | ✅ 운영 가능 |
| `v0.3+/runtime/wd_io.py` | .wd.md 파서·직렬화 | ✅ 운영 가능 |
| `v0.4+/runtime/library.py` | Template Library (자카드 검색) | ⚠️ 벡터 인덱스로 교체 필요 |
| `v0.5+/runtime/evaluator.py` | 룰·PII·Purpose drift deterministic 검사 | ✅ 운영 가능 (LLM-driven 부분만 미구현) |
| `v0.5+/runtime/cascade.py` | Auto-cascade 가드 (depth·팀 경계·디바운스) | ✅ 운영 가능 |
| `v0.5+/runtime/advanced_lineage_view.py` | vis-network Lineage Graph HTML | ✅ 운영 가능 |
| `v0.5+/runtime/run_report.py` | 디폴트 Gantt + WD 트리 HTML | ✅ 운영 가능 |
| `v0.6/runtime/promotion_cycle.py` | Extra WD → 표준 섹션 승격 후보 스캐너 | ✅ 운영 가능 |

### 2.2 데모/PoC 골격 (실 운영 시 교체 필요)

| 파일 | 역할 | 무엇이 가짜인가 |
|---|---|---|
| `v0.3+/runtime/mock_llm.py` | Mock LLM (fixture YAML 반환) | **실 LLM 호출 없음.** 실 Claude/OpenAI API 어댑터로 교체 필요 |
| `v0.3+/adapters/langgraph_adapter.py` | "LangGraph 어댑터" | **실 LangGraph 라이브러리 import 안 함.** Role을 단순 함수 호출로 모사. 실 `langgraph.graph.StateGraph` 사용으로 교체 필요 |
| `v0.4+/adapters/crewai_adapter.py` | "CrewAI 어댑터" | **실 CrewAI 라이브러리 import 안 함.** `Agent`, `Task`, `Crew` 객체 생성 안 함. 셈맨틱만 모사 |
| `v0.6/adapters/autogen_adapter.py` | "AutoGen 어댑터" | **실 AutoGen 라이브러리 import 안 함.** 시스템 메시지 형태만 흉내 |
| `v0.4+/runtime/parallel_executor.py` | 병렬 wave 디스패처 | 실 ThreadPool 사용 — 동작은 하나, mock LLM이라 사실상 직렬과 차이 없음 |
| `examples/role_responses*.yaml` | "LLM 응답" fixture | 사람이 미리 적어둔 텍스트. *진짜로 LLM이 생성한 적 없음* |
| `examples/*_team_blueprint.yaml` | 팀 Blueprint 예제 | L3 Team Composer가 *자동 생성한* 것이 아니라 사람이 직접 작성 |

### 2.3 한 줄 정직한 평가

> "어댑터·LLM·Blueprint 자동 생성 부분은 **데모**다. 데이터 모델·검증·lineage·재실행·평가 가드·문서 포맷·SQLite는 **실 코드**다."

---

## 3. 시스템 아키텍처 1-페이지 요약

```
                ┌──────────────────────────────────────┐
                │  Policy / Rule Layer  (횡단 §7)       │
                │   Base Rules + User Rules            │
                └─────────────────┬────────────────────┘
                                  ▼
[Input]                 ┌─────────────────────┐
ProjectSpec ───► L1 ──► L2 ──► L3 ──► L4 ──► L5 ──► Artifacts + WD set + Lineage + Run Report
                       │      │      │      │      │
                       │      │      │      │      └─ WD 발행(.wd.md), Lineage, Judge 디스패치, Cascade
                       │      │      │      └─ 어댑터 (LangGraph/CrewAI/AutoGen)
                       │      │      └─ Team Blueprint(IR) + Mission(멀티팀)
                       │      └─ Capability Vector + Task DAG
                       └─ ProjectSpec 정규화

                            Template Library (warm-start 검색) ◀──── 산출물 환원
```

핵심 원칙:
1. *어댑터*는 LLM 호출과 그래프 구조만 다룬다.
2. *공통 런타임*이 WD 발행·Lineage·canonical·Judge 디스패치·cascade를 책임진다.
3. 모든 핸드오프는 표준 `.wd.md` 문서로만.
4. 모든 결과는 SQLite Lineage Graph에 append-only로 기록.
5. 같은 IR은 어떤 어댑터로도 같은 hash 결과를 낸다 (v0.6 입증).

---

## 4. 핵심 결정 D-001 ~ D-010 한 줄 요약

| ID | 결정 |
|---|---|
| D-001 | WD 표준 섹션 강제 (Extras로만 예외) |
| D-002 | Stale cascade 디폴트 = `auto-cascade` (가드 6종) |
| D-003 | Capability ontology = 코어 30 + Claude Skills 매핑 (하이브리드) |
| D-004 | 저장소 = SQLite 통일 + Library에 벡터 인덱스 부착 |
| D-005 | 시스템 프롬프트 = 6~8개 표준 변수 슬롯 |
| D-006 | Harness = LangGraph + CrewAI(+ v0.6에 AutoGen) |
| D-007 | Evaluator = 별도 Judge Role 분리 (rule/citation/quality) |
| D-008 | Lineage UX = 디폴트 Gantt+트리 / 고급 그래프 토글 |
| D-009 | Extra WD enum 5종 + 30일/10팀 승격 임계 |
| D-010 | WD 포맷 = Frontmatter(YAML) + Markdown 본문 (`.wd.md`) |

→ §12.3 열린 질문 없음. 변경하려면 *명시적 ADR 후* Decision Log 추가.

---

## 5. 코드 구조 — 어디에 뭐가 있는지

```
v0.3/  ← LangGraph PoC + 공통 런타임 시작
v0.4/  ← v0.3 + CrewAI 어댑터 + 병렬 디스패처 + Mission + Library
v0.5/  ← v0.4 + Evaluator + Cascade + 고급 Lineage 뷰
v0.6/  ← v0.5 + AutoGen 어댑터 + Promotion Cycle
```

**원칙**: 각 vX/ 는 *이전 버전의 슈퍼셋*. 실 운영에서는 최신 `v0.6/` 만 보면 됨. (이전은 단계별 검증 흔적)

### v0.6/ 디렉토리

```
v0.6/
├── runtime/                     # 공통 런타임 (실 코드)
│   ├── types.py                 # IR 데이터클래스
│   ├── canonical.py             # canonical form + SHA-256
│   ├── lineage.py               # SQLite Lineage Store
│   ├── validation.py            # WD 검증
│   ├── wd_io.py                 # .wd.md 파서
│   ├── common.py                # CommonRuntime — 어댑터에 제공되는 서비스
│   ├── executor.py              # 단일 wave Executor
│   ├── parallel_executor.py     # 병렬 wave 디스패처
│   ├── mission.py               # Mission 컨테이너
│   ├── library.py               # Template Library + 자카드 검색
│   ├── evaluator.py             # Judge 디스패치 + deterministic 검사
│   ├── cascade.py               # auto-cascade 가드
│   ├── advanced_lineage_view.py # 고급 Lineage 그래프 HTML
│   ├── run_report.py            # 디폴트 Run Report HTML
│   ├── promotion_cycle.py       # Extra WD 승격 후보 스캔
│   └── mock_llm.py              # ⚠️ 데모용 — 실 LLM 어댑터로 교체 필요
│
├── adapters/                    # ⚠️ 데모 골격 — 실 harness 라이브러리로 교체 필요
│   ├── base.py                  # HarnessAdapter 추상
│   ├── langgraph_adapter.py
│   ├── crewai_adapter.py
│   └── autogen_adapter.py
│
├── examples/                    # ⚠️ Blueprint·응답 fixture (사람이 직접 작성)
│   ├── research_team_blueprint.yaml
│   ├── analysis_team_blueprint.yaml
│   ├── planning_team_blueprint.yaml
│   ├── role_responses.yaml
│   └── role_responses_mission.yaml
│
├── run_e2e.py                   # v0.3 단일 팀 e2e
├── run_v04_e2e.py               # v0.4 멀티팀 + IR 중립성
├── run_v05_mvp.py               # v0.5 Judge + Cascade
└── run_v06_evolution.py         # v0.6 3-adapter 중립성 + Promotion
```

---

## 6. 검증 방법 — 어떻게 실행/확인하는가

### 6.1 환경 준비
```bash
# Python (v0.3+)
pip install pyyaml jsonschema --break-system-packages

# Node (D3 검증)
npm install ajv@8 ajv-formats@3 gray-matter@4 js-yaml@4
```

### 6.2 검증 실행 매트릭스

| 검증 | 명령 | 기대 결과 |
|---|---|---|
| WD 스키마 (D3) | `cd v0.2 && node validate_wd_md.cjs` | 10/10 기대 일치 |
| SQLite DDL (D6) | `cd v0.2 && python3 smoke_test_sqlite.py` | 13테이블 + 조상 CTE 통과 |
| v0.3 단일 팀 e2e | `cd v0.3 && python3 run_e2e.py` | 3 WD, hash 결정성 ✅ |
| v0.4 멀티팀 + IR 중립성 | `cd v0.4 && python3 run_v04_e2e.py` | LangGraph/CrewAI 동일 hash ✅ |
| v0.5 Judge + Cascade | `cd v0.5 && python3 run_v05_mvp.py` | PII 감지·cascade stale 5건 ✅ |
| v0.6 3-adapter + Promotion | `cd v0.6 && python3 run_v06_evolution.py` | 3-way IR 중립성 + 승격 후보 ✅ |

### 6.3 자동화 권장 (Future CI)
```yaml
# .github/workflows/verify.yml (제안)
jobs:
  verify:
    runs:
      - npm ci && cd v0.2 && node validate_wd_md.cjs
      - cd v0.2 && python3 smoke_test_sqlite.py
      - cd v0.6 && python3 run_v06_evolution.py
```

---

## 7. 알려진 한계 (정직하게)

### 7.1 실 LLM 미통합
- 모든 LLM 응답은 `examples/role_responses*.yaml` 의 사람이 적은 fixture
- IR 중립성 입증은 "publish_wd()가 frontmatter+body만으로 hash 계산"이라는 *동어반복적 결정성* — 실 LLM의 비결정성 아래서의 중립성은 미검증

### 7.2 실 harness 라이브러리 미통합
- `import langgraph`, `import crewai`, `import autogen` 모두 안 함
- 어댑터는 "셈맨틱 모사" 수준 — 실 라이브러리의 미세 차이는 통합 시 새로 발견될 수 있음

### 7.3 L1/L2 자동화 미구현
- 자연어 ProjectSpec → 정규화·capability vector·Task DAG 자동 추출 안 됨
- 현재는 사람이 Blueprint YAML을 직접 작성

### 7.4 벡터 검색 PoC 수준
- `library.py` 의 검색은 *태그 자카드 유사도*. semantic 검색 아님
- sentence-transformers 또는 FAISS로 교체 필요

### 7.5 quality_judge LLM-driven 부분 휴리스틱
- `evaluator._heuristic_quality()` 는 단순 길이·섹션 비어있음 검사
- 실 운영에서는 Judge Role의 system_prompt + LLM 호출로 교체

### 7.6 실 사용자·외부 도메인 미검증
- 부록 A "동남아 결제 시장 리포트" 1개 시나리오만 사용
- 다른 도메인·다른 사용자에서 ontology gaps가 나올 수 있음

---

## 8. 후속 작업 진입점

다음 단계의 *상세 계획*은 `Next_Steps_Plan.md` 에 있습니다.

요약:
- **W1. 실 LLM 통합** → mock_llm.py를 Claude/OpenAI 어댑터로 교체
- **W2. 실 harness 통합** → 3개 어댑터 각각 실 라이브러리로 교체, 회귀 테스트 매트릭스
- **W3. 벡터 인덱스 강화** → Library 검색을 FAISS/sentence-transformers로
- **W4. L1/L2 자동화** → 자연어 명세 → ProjectSpec → Capability Vector + Task DAG
- **W5. 외부 베타** → 실 사용자 1~5명, 자기 명세로 end-to-end

권장 순서: **W1 → W2 → W4 → W3 → W5**. W1+W2가 가장 큰 변환점이고, 그 뒤에 자동화/검색 강화, 마지막에 베타.

---

## 9. 이어받는 사람을 위한 빠른 시작

1. `Agent_Team_Auto_Composition_Design_v0.1.md` 정독 — 약 30~45분.
2. `v0.2/v0.2_Final_Gate.md` 로 v0.2 산출 8건 점검.
3. `v0.6/run_v06_evolution.py` 실행해서 시스템이 살아있는지 확인.
4. `v0.2/adapter_spec.md` 정독 — 어댑터/공통 런타임 책임 분담 파악.
5. `Next_Steps_Plan.md` 의 W1 (실 LLM 통합)부터 착수.

문서 인덱스:
- 본 핸드오프: `HANDOFF.md`
- 본 설계: `Agent_Team_Auto_Composition_Design_v0.1.md`
- 결정 아카이브: `Decisions_v0.2_Discussion.md`
- 진행 계획 (히스토리): `Project_Plan_v0.2_and_Beyond.md`
- 완료 보고: `PROJECT_COMPLETION_REPORT.md`
- **다음 단계 계획: `Next_Steps_Plan.md`** ← 이걸 읽어야 다음 작업이 보임.

*핸드오프 끝. 행운을.*
