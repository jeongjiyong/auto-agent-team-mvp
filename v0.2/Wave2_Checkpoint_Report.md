# v0.2 Wave 2 체크포인트 보고서

> **시점**: 2026-05-21 (Wave 2 종료)
> **산출 검토 범위**: D4 (Cap↔Skills), D5 (Cap×Purpose 매트릭스), D6 (SQLite 13테이블), D7 (Judge Role 카탈로그)
> **목적**: Wave 3 진입(D8 어댑터 인터페이스 명세) 전 사용자 리뷰.

---

## 1. 산출 요약

| ID | 산출물 | 위치 | DoD 결과 |
|---|---|---|---|
| D4 | Capability ↔ Skills 매핑 | `v0.2/capability_skill_map.yaml` | ✅ 30개 중 27개에 ≥1 Skill 매핑 (90%, ≥50% 기준 통과). 빈 3건 중 2건은 의도적 LLM-only(critique, insight_extraction). candidate_queue 3건 v0.5 운영 task로 등록 |
| D5 | Capability × Purpose 매트릭스 | `v0.2/capability_purpose_matrix.csv` + `.md` | ✅ 210셀 모두 채움. 부록 A 3팀 Mission·소프트웨어 4팀 Mission 모두 🚫 위반 없음 (⚠️ 1건 사용자 확인 후 통과) |
| D6 | SQLite 13테이블 DDL + 스모크 테스트 | `v0.2/schema_library.sql`, `schema_lineage.sql`, `smoke_test_sqlite.py` | ✅ 모든 검증 통과: 13/13 테이블 적재, WD insert/조회, 3엣지 추가, 조상 recursive CTE 정확히 2건 반환 |
| D7 | Judge Role 카탈로그 | `v0.2/judge_roles.yaml` | ✅ 3 Judge 정의: quality_judge, citation_judge, rule_judge. 각 Judge에 표준 6~8개 변수 프롬프트 슬롯 + ajv 가능 output_schema + 디스패치 룰 |

---

## 2. D5 매트릭스 분포 (210셀)

| 셀 라벨 | 개수 | 비율 |
|---|---:|---:|
| ✅ allow | 65 | 31.0% |
| ⚠️ warn  | 76 | 36.2% |
| 🚫 deny  | 69 | 32.9% |

→ 분포가 균형있게 나옴. 특정 셀이 *모두 ✅* 거나 *모두 🚫* 가 아니어서 매트릭스가 의미 있게 작동함(휴리스틱이 통과해야 할 신호).

### Purpose별 ✅ 개수 (해당 Purpose에서 자연스럽게 쓰는 capability 수)
| Purpose | ✅ allow 셀 개수 |
|---|---:|
| research    | 5  |
| analysis    | 9  |
| planning    | 11 |
| design      | 7  |
| development | 9  |
| testing     | 10 |
| delivery    | 8  |

→ analysis/planning/testing이 가장 다재다능(여러 capability가 자연스럽게 어울림). 시나리오 검증과 일치.

---

## 3. D4 매핑 통계

| 상태 | 개수 | capability |
|---|---:|---|
| mapped (≥1 Skill) | 27 | (대부분) |
| 의도적 empty (LLM-only) | 2 | `critique`, `insight_extraction` |
| candidate_queue | 3 | `cite_management`, `ui_wireframe`, `defect_triage` |
| partial (일부 Skill 부재 명시) | 7 | (skill_map 참고) |
| mapping_rate | **90%** | (27/30, ≥50% DoD 통과) |

candidate_queue 3건은 v0.5 운영 task에 자동 등록 — *marketplace 신선도 정기 재확인*.

---

## 4. D6 스모크 테스트 실행 결과

```
(a) 테이블 적재 — 생성된 14개, 기대 13개
  ⚠️ 예상 외 테이블: ['sqlite_sequence']     ← SQLite AUTOINCREMENT 내부 테이블, 정상
  ✅ 13/13 테이블 적재
(b) WD insert/조회 — research_pack_sea_payment v1 (final, research)  ✅
(c) 엣지 추가 — PERFORMED_BY=3, PRODUCED=3, CONSUMED=2  ✅
(d) 조상 CTE — wd_planning_v2 의 조상 2건:
    depth=1  wd=wd_analysis_v1
    depth=2  wd=wd_research_v1
  ✅ 기대 조상 집합 일치
(extra) Library — capability + eligibility insert/조회 ✅

결과: 모든 검증 통과 (a)(b)(c)(d) + extra. D6 DoD 충족.
```

WD 컬럼 분리(D-010 반영): `frontmatter_json`(JSON, 인덱싱) + `body_md`(TEXT) 구조가 insert·조회에 문제 없음.

---

## 5. D7 Judge 동작 모델 요약

| Judge | 입력 (input_kinds) | 출력 핵심 필드 | 자동 dispatch 트리거 |
|---|---|---|---|
| **rule_judge** | 모든 purpose | `violations[]`, `pass` | wd_status_final, wd_status_draft (조기 피드백) |
| **citation_judge** | research, analysis, planning, delivery | `citations_present`, `missing_citations[]`, `sources_summary` | wd_status_final |
| **quality_judge** | 모든 purpose | `quality_score`, `criteria_scores`, `comments[]` | wd_status_final |

dispatch 순서: **rule_judge → citation_judge → quality_judge** (룰 차단을 가장 먼저). MVP는 순차, v0.5 이후 병렬 검토.

---

## 6. Wave 2 게이트 판정

| 기준 | 결과 | 비고 |
|---|:---:|---|
| D4 DoD: ≥50% capability에 ≥1 Skill 매핑 | ✅ | 27/30 = 90% |
| D5 DoD: 210셀 모두 채움 + 부록 A 시나리오 🚫 위반 없음 | ✅ | ⚠️ 1건 (perf_engineer × statistical_analysis) — 사용자 확인 후 통과 |
| D6 DoD: 13테이블 + WD insert/조회 + 엣지 추가 + 조상 CTE 통과 | ✅ | 스모크 테스트 통과 |
| D7 DoD: ≥3 Judge + output_schema ajv 가능 + 디스패치 룰 | ✅ | 3 Judge 정의 |
| 일관성: D5 매트릭스 결과가 D1 ontology·D3 WD에 모순 없음 | ✅ | research팀의 sources(frontmatter) ↔ research_web/cite_management(✅) 정합 |

→ **Wave 2 통과. Wave 3 (D8 어댑터 인터페이스 명세) 진입 권장.**

---

## 7. Wave 2 중 발견된 부수 사항

1. **defect_triage capability ↔ MCP connector 영역 겹침**: capability_skill_map.yaml의 `defect_triage`는 issue_tracker_skill 후보지만, 실제로는 Linear/Jira MCP connector 영역과 더 가깝다. v0.3 PoC에서 *capability 바인딩이 skill뿐 아니라 MCP connector도 후보*가 되도록 ToolBinding 추상을 정의해야 함 → D8에 반영.
2. **rule_judge는 결정론적 처리가 핵심**: judge_roles.yaml의 rule_judge는 LLM보다 *정규식·정적 검증* 기반으로 설계됨. 즉 *모든 룰 judge가 LLM 호출일 필요는 없다* — Evaluator는 룰 종류에 따라 deterministic vs LLM 두 경로를 가질 것. D8 어댑터 명세에 명시할 사항.
3. **wd_uid (Lineage)** vs **doc_id+version (논리 WD 식별)**: 스모크 테스트에서 두 식별 체계가 자연스럽게 함께 쓰임을 확인. v0.3 어댑터는 발행 시 (doc_id, version, wd_uid) 세 가지를 모두 채워야 함.
4. **canonical hash 검증은 v0.3에서**: v0.2의 WD 예제는 dummy hash. 실제 canonical form → SHA-256 변환은 v0.3 공통 런타임이 책임 (D8 명세 항목).
5. **매트릭스 분포 균형**: ✅/⚠️/🚫가 31/36/33% 균형이라 휴리스틱이 "거의 모두 통과" 또는 "거의 모두 차단" 같은 무의미한 상태가 아님을 확인.

---

## 8. Wave 3 작업 진입 준비

| ID | 내용 | 선행 |
|---|---|---|
| D8 | LangGraph + CrewAI 어댑터 인터페이스 명세 | D1✅ D2✅ D3✅ D4✅ D5✅ D6✅ D7✅ |

선행 7건 모두 충족. 사용자 승인 시 Wave 3 착수.

### D8에서 반영해야 할 Wave 2 부수 사항
- ToolBinding 추상이 Skill + MCP connector를 모두 후보로 받게.
- Evaluator는 Judge별로 *deterministic / LLM-driven* 경로를 분리.
- 발행 단에서 (doc_id, version, wd_uid) 세 식별자 + canonical hash 계산이 어댑터 책임임을 명세.

---

*Wave 2 보고 끝. 검토 후 Wave 3 진행 신호 부탁드립니다.*
