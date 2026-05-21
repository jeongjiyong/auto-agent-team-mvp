# v0.2 진입 전 결정 항목 — 설명 & 추천 (Decision Notes)

> **목적**: 본 설계 문서 §12.3에 남은 7개 열린 질문에 대해, 각각 *무엇이 걸려 있는지*, *선택지*, *추천*과 *근거*를 정리. 사용자 결정 후 §12.4 Decision Log로 옮긴다.
>
> **연관 문서**: `Agent_Team_Auto_Composition_Design_v0.1.md` (v0.1.4)
> **작성일**: 2026-05-21
> **상태**: ✅ **모든 7개 추천 채택 (2026-05-21)** — Decision Log에 D-003 ~ D-009로 기록. 본 노트는 결정의 배경·근거를 보존하기 위한 *아카이브* 로만 유지.

각 항목 형식:
- **무엇이 걸려 있는가**
- **선택지**
- **추천** (✅) — *근거*
- **의사결정 후 영향 받는 섹션**

---

## D-OPEN-1. Capability Ontology — 어디서 가져올 것인가

**무엇이 걸려 있는가**
L2(Analyzer)가 "이 프로젝트에는 어떤 capability가 필요하다"를 식별할 때 *어휘 집합*이 필요하다. 이 어휘가 closed면 LLM 환각이 줄고 매칭이 결정론적이지만 표현력이 제한된다. open이면 표현력은 좋지만 같은 의미가 다른 이름으로 들어와 ontology가 어그러진다. §8.3 Capability×Purpose 매트릭스도 이 어휘에 결정적으로 의존한다.

**선택지**

| 옵션 | 설명 | 장점 | 단점 |
|---|---|---|---|
| A. 완전 자체 정의 | 30~50개 capability를 직접 큐레이트 | 일관성·결정론, 매트릭스 작성 단순 | 도메인 확장 시 직접 추가해야 함 |
| B. 외부 카탈로그 참조 | O*NET, ESCO, Claude Skills 등 외부 어휘 사용 | 풍부한 도메인 커버, 사회적 의미 정합 | 입자도(粒度) 불일치, 라이선스, 잡음 |
| C. 하이브리드 | 코어는 자체 + 외부 카탈로그를 *매핑*으로 확장 | 안정성+확장성 양립 | 매핑 유지 비용 |

**추천 ✅ — C. 하이브리드 (자체 코어 30개 + Claude Skills 매핑)**
- 코어 30개는 §8.3 매트릭스가 결정론적으로 작동하기 위한 *기본 단위*. 여기에 환각 여지를 두면 시스템 전체 신뢰성이 무너진다.
- Claude Skills marketplace는 이미 *도메인 단위로 검증된 단위*가 누적되고 있으므로, 도메인 확장은 거기에 위임 — Skills와 코어 capability 간 다대다 매핑 테이블을 유지.
- 사용자가 새 도메인을 들고 오면: 먼저 매핑 테이블 조회 → 없으면 LLM 후보 추출 + *사용자 승인 후* 매핑 테이블에 등록.

**영향 받는 섹션**: §4.2 (L2 산출 형식), §8.3 (매트릭스 입력 어휘), §11 (Template Library 검색 키)

---

## D-OPEN-2. Template Library / Lineage Graph 저장소

**무엇이 걸려 있는가**
두 저장소는 *읽기·쓰기 패턴이 다르다*.
- **Template Library**: 쓰기 드물, 검색 자주(특히 semantic 검색), 메타데이터 풍부.
- **Lineage Graph**: 쓰기 자주(append-only), 그래프 traversal 쿼리, 절대 손실 금지.

선택을 너무 늦추면 v0.4 어댑터 작성에 영향이 크다.

**선택지**

Library:
- 파일(JSON/YAML in git) — 인스펙션 쉽지만 검색·동시성 약함
- SQLite — 검색·동시성 충분, 운영 단순
- 벡터 DB(Chroma/Qdrant) — semantic warm-start 강함, 메타 쿼리 약함
- 그래프 DB — 과한 선택

Lineage:
- 파일 append-only JSONL — 가장 단순, 인덱싱 직접
- SQLite (append-only 테이블) — recursive CTE로 그래프 쿼리 가능
- 그래프 DB(Neo4j 등) — 가장 자연스러우나 운영 비용

**추천 ✅ — 둘 다 SQLite 기반, Library에는 벡터 인덱스(FAISS/Chroma) 부착**
- **Library**: SQLite로 메타데이터 + JSON 컬럼에 Blueprint 본문 + 별도 벡터 인덱스로 semantic 검색. 단일 운영 단위.
- **Lineage**: SQLite append-only. (TaskRun, AgentInstance, WorkDocument, PerformedBy, Produced, Consumed) 6개 테이블이면 충분. Run Report 시각화는 SQL 쿼리로.
- v0.5 MVP까지는 단일 머신·단일 SQLite 파일이 운영 부담 최소. 그래프 DB는 *규모와 쿼리 패턴*이 명확해진 v0.6+에 도입 검토.
- 파일 옵션은 사람 인스펙션엔 좋지만 동시 쓰기·인덱스가 약해 장기적으로 빚이 된다.

**영향 받는 섹션**: §10.5 (Lineage), §11.3 (Library), v0.2 인터페이스 명세

---

## D-OPEN-3. 시스템 프롬프트 추상화 범위

**무엇이 걸려 있는가**
Role의 `system_prompt_template`에 변수가 너무 적으면 Role 재사용 시 매번 본문을 갈아끼워야 한다(재사용성↓). 너무 많으면 변수의 *의도*가 흐려지고 LLM 출력 일관성↓, 디버깅↑.

**선택지**

| 옵션 | 변수 예 | 특징 |
|---|---|---|
| A. 최소 | `{purpose_boundary}`, `{rules_block}` | 안정적이지만 새 도메인 적응이 약함 |
| B. 중간 | 위 + `{role_responsibility}`, `{tools_summary}`, `{output_schema_summary}`, `{handoff_context}` | 재사용성·안정성 균형 |
| C. 최대 | 위 + `{team_members}`, `{team_topology}`, `{upstream_doc_ids}`, `{downstream_consumers}` 등 | 가장 유연하지만 변수 폭증, 의미 모호 |

**추천 ✅ — B. 중간**
- A는 도메인 적응이 부족하여 Role을 fork하면 결국 본문을 직접 손대야 한다 → Library의 재사용 가치가 떨어짐.
- C는 변수가 12개 이상이 되며, LLM이 *변수 이름의 의도*를 잘못 해석할 위험이 누적된다(특히 약한 모델에서). 또한 변수 값의 *길이*가 프롬프트 토큰의 다수를 차지하면 본문 의도 자체가 묻힐 수 있다.
- B의 6~8개 변수는 "Role을 fork할 때 갈아끼우는 면적"이 명확하고, 테스트·골든파일 작성이 가능하다.

**영향 받는 섹션**: §5 Role 스키마, §7.4 (룰 → prompt_snippet 컴파일), §9 어댑터별 prompt 조립

---

## D-OPEN-4. 추가 Harness — 1차 지원 범위에 둘 것인가

**무엇이 걸려 있는가**
어댑터를 늘리면 IR 중립성을 *진짜로* 검증할 수 있다. 그러나 어댑터마다 신규 버그·새 시맨틱 매핑·테스트 매트릭스가 따라온다.

**선택지**

| 후보 | 강점 | 비고 |
|---|---|---|
| AutoGen | 대화-기반 멀티에이전트, conversation-as-DAG | IR이 다른 패러다임을 견디는지 stress test에 적합 |
| OpenAI Swarm | 가볍고 agent handoff 추상 | 표현력 제한적, IR 일부만 매핑 |
| LangChain Agents | 단일 에이전트 중심 | 본 시스템의 멀티팀 추상과 결이 다름 |
| 추가 안 함 | LangGraph + CrewAI로 v0.5까지 | 안정 운영에 집중 |

**추천 ✅ — v0.5까지는 LangGraph + CrewAI만, v0.6에 AutoGen 검토**
- 두 어댑터로 *IR의 진짜 중립성*을 검증하고, MVP 사용자 피드백을 받는 데 집중.
- AutoGen은 *대화 흐름을 워크플로우의 1급 시민*으로 두는 다른 추상이라, IR이 안 깨지면 진짜 중립성이 입증된다 — 그러나 MVP 전엔 비용이 정당화되지 않음.
- Swarm/LangChain은 v0.6+ 에서도 우선순위 낮음(가치 한정적).

**영향 받는 섹션**: §9 매핑, §13 로드맵

---

## D-OPEN-5. Evaluator — Judge Role 분리 여부

**무엇이 걸려 있는가**
평가 항목별로 LLM 호출 프롬프트가 흩어지면 일관성·튜닝·골든파일 관리가 어렵다. 또한 *작업하는 Role*이 동시에 평가를 겸하면 self-judge bias가 들어간다.

**선택지**

| 옵션 | 설명 | 비고 |
|---|---|---|
| A. 인라인 | 평가 항목마다 코드에 직접 LLM 호출 박음 | 가장 빠른 구현, 가장 빨리 빚 |
| B. Judge Role 분리 | 별도 Role(들)로 정의 — system_prompt, output_schema, rules 모두 표준 적용 | Role 추상 그대로 활용 |
| C. Judge Team | Mission의 마지막에 purpose=`testing`/`delivery` 팀이 평가 겸 수행 | 작업과 평가 컨텍스트가 섞임 — self-judge 위험 |

**추천 ✅ — B. Judge Role 분리**
- Role 추상의 핵심 가치를 그대로 받음: 시스템 프롬프트가 한 곳, output_schema로 결과 강제(`{quality, citations_ok, rule_violations, ...}`), Rule 자동 적용(예: `base.no_fabrication`이 *평가 답변에도* 적용됨).
- 작업 Role과 *컨텍스트 분리*가 명확해 self-judge bias 회피. 다만 Judge Role도 Library의 평가 결과로 *판단 품질*을 다시 평가받아야 한다(메타 평가, v0.6+).
- 평가 종류별로 *여러 Judge Role*(quality_judge, citation_judge, rule_judge)이 자연스럽게 분화 가능.

**영향 받는 섹션**: §4.5 Evaluator, §5 Role 스키마, §11.4 학습 신호 위계

---

## D-OPEN-6. Lineage UX 노출 범위

**무엇이 걸려 있는가**
Lineage Graph는 매우 풍부한 데이터이지만 일반 사용자에겐 *과잉 정보*. 디폴트로 무엇까지 보여줄지, 어디부터 "고급" 인터페이스로 둘지가 MVP UX의 핵심.

**선택지**

| 옵션 | 디폴트 화면 | 비고 |
|---|---|---|
| A. 미니멀 | "어떤 문서가 어떤 task에서 나왔나" 1단 리스트 | 가벼움, 다만 흐름 파악 약함 |
| B. 표준 | Gantt(시간) + 산출 트리 + 클릭 시 상세 패널 | 일반 사용자에 충분 |
| C. 풀 | 위 + Lineage Graph 시각화(노드-엣지) + 검색 | 강력하지만 학습 곡선 |

**추천 ✅ — 디폴트 B, 토글로 C ("고급 보기")**
- 일반 사용자는 Gantt + 트리로 "내 프로젝트가 어떻게 흘러갔는가"를 충분히 파악.
- "왜 이 결과가 이렇게 나왔지?"를 깊게 보고 싶을 때만 고급 보기로 그래프 노드-엣지를 펼친다.
- 미니멀(A) 단독은 멀티팀·재실행을 한 화면에서 추적하기 어렵다 → MVP 단계에서도 일반 사용자 불만 가능성.

**영향 받는 섹션**: §10.8 Run Report 시방, v0.5 UX 계획

---

## D-OPEN-7. Extra WD `kind` 초기 집합 & 표준 섹션 승격 임계

**무엇이 걸려 있는가**
Extra WD의 `kind`가 무한 확장되면 표준 스키마의 *경계*가 흐려진다. 초기 enum이 너무 넓으면 남용 신호로 작용하지 못하고, 너무 좁으면 합법적 예외도 막힌다. 또 *어느 시점에 표준 섹션으로 승격할지* 규칙이 필요하다.

**선택지 — 초기 enum**

| 후보 | 설명 |
|---|---|
| `meeting_notes` | 회의·결정 회의록 |
| `design_board` | 와이어프레임·무드보드·아키텍처 보드 |
| `raw_dataset` | 정제 전 원시 데이터 묶음 |
| `decision_log` | 단발성 결정 기록(트레이드오프 표) |
| `interview_transcript` | 인터뷰·증언 transcript |
| `ad_hoc` | 위에 없는 진짜 예외 |

**선택지 — 승격 임계**
- (a) 시간 기준: "최근 N일 동안 K팀 이상이 동일 kind 사용 → 표준화 검토"
- (b) 비율 기준: "전체 WD의 X% 이상에서 동일 kind가 *표준 섹션을 대체*해 사용 → 자동 검토"
- (c) 수동 — 운영자 판단

**추천 ✅ — 초기 enum 5개(`meeting_notes`, `design_board`, `raw_dataset`, `decision_log`, `ad_hoc`) + 승격 임계 (a) "30일 / 10팀"**
- `interview_transcript`는 *meeting_notes의 변종*으로 흡수 가능 → 시작은 5개로.
- (a) 시간·팀수 임계가 (b) 비율 임계보다 *현실의 보편성*을 더 잘 반영한다(소수 팀이 많이 쓴 사례를 표준화하면 다른 팀에 부적합).
- 30일/10팀은 휴리스틱 시작값. Library에 데이터가 누적되면 튜닝.
- 승격 결정은 항상 *사용자 검토*를 거친다(자동 제안 → 수동 승인).

**영향 받는 섹션**: §10.2.2 Extra WD 절차 표 보강

---

## 추천을 한 줄로 모은 요약

| # | 항목 | 추천 요약 |
|---|---|---|
| 1 | Capability Ontology | **하이브리드**: 자체 코어 30개 + Claude Skills 매핑 |
| 2 | 저장소 | **SQLite 통일** + Library에 벡터 인덱스 부착 |
| 3 | 프롬프트 추상화 | **중간**: 6~8개 변수 |
| 4 | 추가 Harness | **현행 유지** (v0.5까지 LangGraph+CrewAI), v0.6에 AutoGen |
| 5 | Judge | **별도 Judge Role 분리** |
| 6 | Lineage UX | **디폴트 표준 (Gantt+트리)**, 고급 그래프는 토글 |
| 7 | Extra WD enum & 승격 | **5개 enum + 30일/10팀 임계** |

---

## 결정 후 처리

각 항목이 확정되면 본 설계 문서 §12.4 Decision Log에 다음 양식으로 추가한다:

```
| D-003 | Capability ontology = 하이브리드 (자체 코어 30 + Claude Skills 매핑) | 2026-05-?? | v0.1.4 |
| D-004 | Library/Lineage 저장소 = SQLite + 벡터 인덱스 | ...
...
```

각 결정은 §11 / §12.3 / §13 로드맵에 즉시 반영되며, v0.2 작성 시 *합의된 결정만 다시 본문에 들어간다*.

*문서 끝.*
