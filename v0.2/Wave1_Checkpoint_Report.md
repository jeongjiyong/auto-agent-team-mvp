# v0.2 Wave 1 체크포인트 보고서

> **시점**: 2026-05-21 (Wave 1 종료)
> **산출 검토 범위**: D1 (Core Capability Ontology), D2 (Base Rule Set), D3 (Work Document v1 JSON Schema)
> **목적**: Wave 2 진입 전 사용자 리뷰 — 토대(어휘·룰·WD)가 부록 A를 표현하고 신규 도메인 1건도 커버하는지 확인.

---

## 1. 산출 요약

| ID | 산출물 | 위치 | DoD 결과 |
|---|---|---|---|
| D1 | Core Capability Ontology 30개 | `v0.2/core_capabilities.yaml` | ✅ 부록 A·신규 도메인 시나리오 모두 30개 안에서 표현 가능, gaps=[] |
| D2 | Base Rule Set 완성본 (8 룰) | `v0.2/base_rules.yaml` | ✅ 8 룰 모두 `compiles_to`에 prompt_snippet/tool_constraints/eval_check 중 ≥1 영역 채움. 어댑터 1:1 매핑 가능 |
| D3 | Work Document v1 JSON Schema + 예제 10건 | `v0.2/wd_v1.schema.json`, `v0.2/wd_examples/` | ✅ ajv(draft 2020-12) 검증: positive 7건 모두 valid, negative 3건 모두 invalid (10/10 기대 일치) |

검증 스크립트: `v0.2/validate_wd_examples.cjs` (ajv-2020 + ajv-formats 사용, 재실행 가능).

---

## 2. 30개 Capability 분포 (D1)

| Purpose | 개수 | capability ID |
|---|---|---|
| research | 5 | research_web, summarize_long_doc, cite_management, source_validation, data_cleaning |
| analysis | 5 | statistical_analysis, chart_authoring, insight_extraction, critique, fact_check |
| planning | 4 | strategy_drafting, prioritization, roadmap_authoring, risk_analysis |
| design | 5 | requirements_elicitation, architecture_design, ui_wireframe, api_design, trade_off_analysis |
| development | 5 | code_python, code_typescript_js, code_general, code_review, debugging |
| testing | 3 | unit_test_author, integration_test_author, defect_triage |
| delivery | 3 | docs_authoring, release_packaging, stakeholder_briefing |
| **합계** | **30** | |

**커버리지 검증** (D1 DoD):
- 부록 A 3팀 Mission(research/analysis/planning + delivery 일부) — 30개 안에서 모두 표현됨.
- 신규 도메인 시나리오 "사내 채용 채널 효율 분석 + 개선 기획" — 30개 안에서 표현됨.
- 빈 자리 없음. v0.3 PoC 중 추가 도메인을 만나면 +N 확장 검토.

---

## 3. Base Rule Set 컴파일 가능성 매트릭스 (D2)

| 룰 | prompt_snippet | tool_constraints | eval_check |
|---|:---:|:---:|:---:|
| base.cite_sources | ✅ | – | ✅ |
| base.no_fabrication | ✅ | – | ✅ |
| base.schema_conformance | – | ✅ enforce_output_schema | ✅ |
| base.reviewer_required | – | ✅ process_requirement | ✅ |
| base.tool_allowlist | – | ✅ allow_only_declared | ✅ |
| base.no_secret_leak | ✅ | ✅ redact_patterns | ✅ |
| base.bounded_runtime | – | ✅ budget_caps | ✅ |
| base.observability | – | ✅ trace_required | ✅ |

→ 모든 룰이 *실행 가능한* 영역에 컴파일됨. 가장 강한 룰 3개(cite/no_fabrication/no_secret_leak)는 3 영역 모두 채움.

---

## 4. WD JSON Schema 검증 결과 (D3)

```
✅ NEG_extras_without_rationale.json  [expected=invalid, got=invalid]
✅ NEG_missing_required_section.json  [expected=invalid, got=invalid]
✅ NEG_wrong_section_name.json        [expected=invalid, got=invalid]
✅ analysis_minimal.json              [expected=valid, got=valid]
✅ delivery_minimal.json              [expected=valid, got=valid]
✅ design_minimal.json                [expected=valid, got=valid]
✅ development_minimal.json           [expected=valid, got=valid]
✅ planning_minimal.json              [expected=valid, got=valid]
✅ research_minimal.json              [expected=valid, got=valid]
✅ testing_minimal.json               [expected=valid, got=valid]

총 10건 / 기대대로 동작: 10 / 기대와 다름: 0
```

검증된 사항:
- Purpose별 표준 섹션 강제 (research의 `gaps`, analysis의 `caveats` 등)
- 섹션 이름 case-sensitive (오타 `finding` → 거부)
- Extras 사용 시 `rationale` + `approved_by` 필수
- `hash` 64자 hex 강제
- `additionalProperties: false`로 의도치 않은 키 차단

---

## 5. 시나리오 일관성 점검 — 부록 A를 D1~D3로 표현

| 단계 | 사용한 capability(D1) | 적용된 룰(D2) | 산출 WD 예제(D3) |
|---|---|---|---|
| Team A research | research_web, summarize_long_doc, cite_management, source_validation | cite_sources, no_fabrication, schema_conformance | `research_minimal.json` |
| Team B analysis | statistical_analysis, chart_authoring, insight_extraction, critique, fact_check | + reviewer_required | `analysis_minimal.json` |
| Team C planning | strategy_drafting, prioritization, risk_analysis, critique | + observability | `planning_minimal.json` |
| (확장) Team development | code_python, code_review, debugging | + tool_allowlist, no_secret_leak | `development_minimal.json` |
| (확장) Team testing | integration_test_author, defect_triage | + reviewer_required | `testing_minimal.json` |
| (확장) Team delivery | docs_authoring, release_packaging, stakeholder_briefing | + observability | `delivery_minimal.json` |

→ 부록 A의 3팀 Mission이 D1·D2·D3만으로 표현 가능함을 확인. 소프트웨어 프로젝트형(design→dev→test→delivery)도 같은 토대로 표현됨.

---

## 6. Wave 1 게이트 판정

| 기준 | 결과 | 비고 |
|---|:---:|---|
| D1 DoD: 부록 A + 신규 도메인 표현 가능, gaps=[] | ✅ | §2 |
| D2 DoD: 8 룰 모두 결정론적 컴파일 가능 | ✅ | §3 |
| D3 DoD: 7 positive valid + 3 negative invalid | ✅ | §4 |
| 시나리오 일관성: D1·D2·D3가 한 시나리오 안에서 모순 없이 결합 | ✅ | §5 |

→ **Wave 1 통과. Wave 2 진입 권장.**

---

## 7. Wave 1 중 발견된 부수 사항 (Wave 2/3에서 반영)

1. **Sources 객체화 결정**: 검증 강도를 위해 research의 `sources` 항목을 단순 문자열이 아니라 `{title, url, accessed_at, ...}` 객체로 강제했다. D4(Capability↔Skills 매핑)와 D7(citation_judge)도 이 구조를 전제로 작성.
2. **Purpose-specific reviewer 힌트**: `base.reviewer_required` 컴파일 시 Purpose별 *선호 reviewer capability* 매핑(예: research→fact_check, development→code_review)을 명시함. D7 Judge Role 카탈로그와 직접 연결됨.
3. **Redact patterns 표준화**: `base.no_secret_leak`에 6개 정규식 enum(api_key/aws_key/jwt/ssn_kr/email/phone_kr)을 박았다. v0.3 어댑터가 출력 단에서 이 패턴으로 마스킹할 수 있도록 *공통 런타임*에 함수로 노출 예정.
4. **테스트 인프라**: `validate_wd_examples.cjs`는 v0.3 CI의 일부로 그대로 승격 — *모든 PR에서 WD 예제 검증*을 기본 게이트로 추가.

---

## 8. Wave 2 작업 진입 준비

다음 4건이 Wave 2에서 병렬로 시작됩니다.

| ID | 내용 | 선행 |
|---|---|---|
| D4 | Capability ↔ Claude Skills 매핑 | D1 ✅ |
| D5 | Capability × Purpose 매트릭스 (30×7 = 210셀) | D1 ✅ |
| D6 | SQLite 13테이블 DDL (Library 7 + Lineage 6) | D3 ✅ |
| D7 | Judge Role 카탈로그 (≥3 role) | D2 ✅, D3 ✅ |

모든 선행 충족됨. 사용자 승인 시 Wave 2 착수.

---

*Wave 1 보고 끝.*

---

## 부록: D3 Amendment — Hybrid `.wd.md` 채택 (2026-05-21)

Wave 1 보고 직후 사용자 검토에서 *WD 포맷 재검토 요청*이 있었고, 비교 분석 결과 `Frontmatter(YAML) + Markdown 본문` 하이브리드(.wd.md)로 D3을 재작성하기로 결정(D-010).

### 재작성 산출
| 파일 | 역할 |
|---|---|
| `v0.2/wd_v1_md.schema.json` | Frontmatter 슬림 스키마 (구조화 데이터만) |
| `v0.2/wd_v1_md_body_sections.yaml` | 본문 H2 섹션 규칙 (Purpose별 required_h2, list_h2) + canonical form 정의 |
| `v0.2/wd_examples/*.wd.md` | positive 7건 + negative 3건 |
| `v0.2/validate_wd_md.cjs` | 검증 스크립트 (ajv + gray-matter + js-yaml) |

### 재검증 결과
```
✅ NEG_extras_without_rationale.wd.md  [expected=invalid, got=invalid]
✅ NEG_missing_required_h2.wd.md       [expected=invalid, got=invalid]
✅ NEG_wrong_h2_name.wd.md             [expected=invalid, got=invalid]
✅ analysis_minimal.wd.md              [expected=valid, got=valid]
✅ delivery_minimal.wd.md              [expected=valid, got=valid]
✅ design_minimal.wd.md                [expected=valid, got=valid]
✅ development_minimal.wd.md           [expected=valid, got=valid]
✅ planning_minimal.wd.md              [expected=valid, got=valid]
✅ research_minimal.wd.md              [expected=valid, got=valid]
✅ testing_minimal.wd.md               [expected=valid, got=valid]

총 10건 / 기대대로: 10 / 어긋남: 0
```

→ D3 DoD 동등 통과. 검증력은 줄지 않고, 본문이 deliverable에 가까워지며 LLM 출력 친화도가 향상됨.

### 후속 영향
- **D6 SQLite 스키마**: WD 컬럼을 `frontmatter_json`(JSON, 인덱싱·쿼리용) + `body_md`(TEXT)로 분리. D6 작성 시 반영.
- **D8 어댑터 명세**: 발행 단에서 frontmatter struct + markdown body 합성, canonical form 적용, SHA-256 계산까지 어댑터 책임.
- **본 설계 문서**: v0.1.4 → v0.1.5 갱신 완료 (§10.2, §10.2.1, §10.2.3 신규, Decision Log D-010 추가).
- **레거시 `.json` 예제**: `wd_examples/*.json`은 *비교용 아카이브*로 그대로 두되, 정식 산출은 `.wd.md`만 사용.

**검토 후 Wave 2 진행 신호 부탁드립니다.**
