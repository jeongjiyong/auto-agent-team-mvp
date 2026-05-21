# auto-agent-team-mvp

> 자연어 명세를 받아 harness 아키텍처(LangGraph/CrewAI/AutoGen) 위에서 동작하는 Agent 팀을 자동으로 구성·실행하고, 산출물을 표준 `.wd.md` 문서로 정리해 추적 가능한 형태로 돌려주는 메타-에이전트 시스템.

**상태**: v1.0 운영 진입 게이트 통과. 실 LLM 통합·실 LangGraph 어댑터·자동 팀 구성·비용 가시화·정액 요금제 지원 완료.

---

## 빠른 시작

```bash
# 1. 의존성
pip install pyyaml jsonschema langgraph langchain-core scikit-learn

# 2. LLM 키 (둘 중 하나 — 없으면 mock 모드)
export ANTHROPIC_API_KEY="sk-ant-..."
# 또는 정액제(구독)
export CLAUDE_CODE_OAUTH_TOKEN="..."

# 3. 명세 1건 → 자동 팀 구성·실행
cd v1.0
python3 cli_run.py beta_samples/sea_payment_spec.md --out-dir ./output

# 4. 결과
open ./output/run_report.html
```

자세한 사용법: [`v1.0/BETA_USER_GUIDE.md`](v1.0/BETA_USER_GUIDE.md)

---

## 핵심 가설 (검증 완료)

> "어댑터는 LLM 호출과 그래프 구조만 다루고, 시스템 의미는 공통 런타임이 결정한다 — 따라서 같은 IR을 어떤 harness에서 실행해도 같은 결과를 만든다."

| 검증 | 결과 |
|---|:---:|
| 셈맨틱 모사 어댑터 3종(LangGraph/CrewAI/AutoGen) → 동일 hash 7 WD | v0.6 ✅ |
| 실 LangGraph 라이브러리(StateGraph) ↔ 모사 어댑터 → 동일 hash | v0.8 ✅ |
| 자연어 명세 1건 → 자동 3-팀 Mission → 6 WD | v1.0 ✅ |
| 정액 요금제 (Pro/Team 구독) 자동 분기 + 요청 cap | W1+보완 ✅ |

---

## 디렉토리 구조

```
.
├── README.md                                # 본 문서
├── HANDOFF.md                                # 다른 사람이 이어받기 위한 핸드오프
├── Agent_Team_Auto_Composition_Design_v0.1.md  # v0.1.5 본 설계
├── Decisions_v0.2_Discussion.md              # 결정 D-003~D-009 근거
├── Project_Plan_v0.2_and_Beyond.md           # v0.2 진행 계획 (히스토리)
├── Next_Steps_Plan.md                        # v0.6 PoC → v1.0 전환 계획
├── PROJECT_COMPLETION_REPORT.md              # v0.6 완료 보고
├── SETUP_GITHUB.md                           # GitHub 셋업 가이드
│
├── v0.2/                                     # 상세 설계 8 산출 (D1~D8)
│   ├── core_capabilities.yaml                # 30개 Capability ontology
│   ├── base_rules.yaml                       # 8개 Base Rule
│   ├── wd_v1_md.schema.json                  # Work Document 스키마
│   ├── wd_v1_md_body_sections.yaml           # 본문 H2 규칙
│   ├── capability_skill_map.yaml             # Capability ↔ Skills
│   ├── capability_purpose_matrix.csv         # 30×7 적격성 매트릭스
│   ├── schema_library.sql / schema_lineage.sql  # SQLite 13테이블
│   ├── judge_roles.yaml                      # Judge Role 3종
│   ├── adapter_spec.md                       # 어댑터 인터페이스 명세
│   ├── Wave1_Checkpoint_Report.md            # Wave 1 보고
│   ├── Wave2_Checkpoint_Report.md            # Wave 2 보고
│   └── v0.2_Final_Gate.md                    # v0.2 최종 게이트
│
├── v0.3/ → v0.6/                             # 단계별 PoC (히스토리)
│   v0.3: LangGraph PoC (단일 팀)
│   v0.4: CrewAI + 멀티팀 + Library
│   v0.5: Judge + Cascade + UX
│   v0.6: AutoGen + Promotion Cycle
│
├── v0.7/                                     # W1: 실 LLM 통합 토대
│   └── W1_Completion_Report.md
│
├── v0.8/                                     # W2: 실 LangGraph + W3: TF-IDF
│
├── v0.9/                                     # W4: L1/L2/L3 자동화
│
└── v1.0/                                     # 운영 가능 시스템 ← 본격 사용
    ├── runtime/                              # 공통 런타임
    ├── adapters/                             # Harness 어댑터
    ├── beta_samples/                         # 베타용 샘플
    ├── cli_run.py                            # end-to-end CLI
    ├── BETA_USER_GUIDE.md
    └── V1_FINAL_GATE.md
```

각 vX.Y/ 는 이전 버전의 슈퍼셋. 실 운영은 **v1.0/** 만 사용하면 됩니다.

---

## 주요 결정사항 (10건)

| ID | 결정 |
|---|---|
| D-001 | WD 표준 섹션 강제 (Extras 절차로만 예외) |
| D-002 | Stale cascade 디폴트 = `auto-cascade` |
| D-003 | Capability ontology = 코어 30 + Claude Skills 매핑 |
| D-004 | 저장소 = SQLite + 벡터 인덱스 |
| D-005 | 시스템 프롬프트 = 6~8개 표준 변수 |
| D-006 | Harness = LangGraph + CrewAI(+ AutoGen v0.6) |
| D-007 | Evaluator = 별도 Judge Role 분리 |
| D-008 | Lineage UX = 디폴트 Gantt+트리 / 고급 그래프 토글 |
| D-009 | Extra WD enum 5종 + 30일/10팀 승격 임계 |
| D-010 | WD 포맷 = Frontmatter(YAML) + Markdown 본문 (`.wd.md`) |

---

## 검증 매트릭스 (재현 가능)

```bash
# v0.2 산출 검증
cd v0.2
node validate_wd_md.cjs                  # 10/10 WD 스키마
python3 smoke_test_sqlite.py              # 13테이블 + 조상 CTE

# v0.3 ~ v0.6 PoC
cd ../v0.6 && python3 run_v06_evolution.py   # 3-adapter IR 중립성

# v0.7 W1 (실 LLM 토대)
cd ../v0.7 && python3 run_v07_w1.py            # 6/6

# v0.8 W2/W3
cd ../v0.8 && python3 run_v08_w2.py            # 실 LangGraph
python3 run_v08_w3.py                          # TF-IDF Library

# v0.9 W4 (자동화)
cd ../v0.9 && python3 run_v09_w4.py            # L1/L2/L3 5/5

# v1.0 운영
cd ../v1.0 && python3 cli_run.py beta_samples/sea_payment_spec.md \
    --provider mock --mock-responses beta_samples/mock_responses.yaml \
    --out-dir ./output
```

---

## 한계 & 다음 단계 (v1.1 후속)

- **CrewAI 실 라이브러리 통합**: 현재 셈맨틱 모사. v1.1에서 `pip install crewai`.
- **L2 LLM 보조**: 현재는 키워드 규칙. LLM 후처리로 모호 항목 사용자 confirm.
- **외부 사용자 베타**: 가이드 완료, 실 모집은 운영 단계.
- **벡터 검색 강화**: TF-IDF → sentence-transformers + FAISS.
- **AutoGen 실 통합**: 셈맨틱 모사만 검증됨.

---

## 라이선스

MIT (또는 사용자가 선택)

---

## 참고

- 본 설계: `Agent_Team_Auto_Composition_Design_v0.1.md` (v0.1.5)
- 핸드오프: `HANDOFF.md`
- 다음 단계 계획: `Next_Steps_Plan.md`
- v1.0 게이트: `v1.0/V1_FINAL_GATE.md`
