# Capability × Purpose 적격성 매트릭스 (D5 / v0.2)

> 30개 코어 capability × 7 Purpose = 210셀. ✅ 허용 / ⚠️ 주의(사용자 확인 필요) / 🚫 금지.
> 본 매트릭스는 L3 Team Composer의 **휴리스틱 4 (Purpose Boundary, hard)** 입력. 🚫 셀의 capability는 해당 Purpose 팀에 절대 포함되지 않으며, ⚠️ 는 사용자 확인 후 통과한다.
>
> 원본 데이터: `capability_purpose_matrix.csv` (프로그램 입력용)

## 매트릭스

| capability | research | analysis | planning | design | development | testing | delivery |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| research_web              | ✅ | ✅ | ⚠️ | ⚠️ | 🚫 | 🚫 | 🚫 |
| summarize_long_doc        | ✅ | ✅ | ✅ | ⚠️ | 🚫 | 🚫 | ✅ |
| cite_management           | ✅ | ✅ | ✅ | ⚠️ | 🚫 | 🚫 | ⚠️ |
| source_validation         | ✅ | ✅ | ⚠️ | 🚫 | 🚫 | 🚫 | 🚫 |
| data_cleaning             | ✅ | ✅ | 🚫 | 🚫 | ⚠️ | ⚠️ | 🚫 |
| statistical_analysis      | ⚠️ | ✅ | ⚠️ | 🚫 | 🚫 | ⚠️ | 🚫 |
| chart_authoring           | ⚠️ | ✅ | ✅ | ⚠️ | 🚫 | ⚠️ | ✅ |
| insight_extraction        | ⚠️ | ✅ | ✅ | ⚠️ | 🚫 | 🚫 | ✅ |
| critique                  | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ⚠️ |
| fact_check                | ✅ | ✅ | ✅ | ⚠️ | 🚫 | ⚠️ | ✅ |
| strategy_drafting         | 🚫 | ⚠️ | ✅ | ⚠️ | 🚫 | 🚫 | ⚠️ |
| prioritization            | 🚫 | ⚠️ | ✅ | ⚠️ | ⚠️ | ✅ | ⚠️ |
| roadmap_authoring         | 🚫 | 🚫 | ✅ | ⚠️ | 🚫 | 🚫 | ✅ |
| risk_analysis             | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ⚠️ |
| requirements_elicitation  | ⚠️ | 🚫 | ✅ | ✅ | 🚫 | ⚠️ | 🚫 |
| architecture_design       | 🚫 | 🚫 | ⚠️ | ✅ | ⚠️ | 🚫 | 🚫 |
| ui_wireframe              | 🚫 | 🚫 | ⚠️ | ✅ | ⚠️ | 🚫 | 🚫 |
| api_design                | 🚫 | 🚫 | 🚫 | ✅ | ⚠️ | ⚠️ | ⚠️ |
| trade_off_analysis        | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ⚠️ | ⚠️ |
| code_python               | ⚠️ | ⚠️ | 🚫 | 🚫 | ✅ | ✅ | ⚠️ |
| code_typescript_js        | 🚫 | ⚠️ | 🚫 | 🚫 | ✅ | ✅ | ⚠️ |
| code_general              | 🚫 | ⚠️ | 🚫 | 🚫 | ✅ | ✅ | ⚠️ |
| code_review               | 🚫 | 🚫 | 🚫 | ⚠️ | ✅ | ✅ | ⚠️ |
| debugging                 | 🚫 | 🚫 | 🚫 | 🚫 | ✅ | ✅ | 🚫 |
| unit_test_author          | 🚫 | 🚫 | 🚫 | 🚫 | ⚠️ | ✅ | 🚫 |
| integration_test_author   | 🚫 | 🚫 | 🚫 | 🚫 | ⚠️ | ✅ | ⚠️ |
| defect_triage             | 🚫 | 🚫 | ⚠️ | ⚠️ | ⚠️ | ✅ | ⚠️ |
| docs_authoring            | ⚠️ | ✅ | ✅ | ✅ | ⚠️ | ✅ | ✅ |
| release_packaging         | 🚫 | 🚫 | 🚫 | 🚫 | ⚠️ | ⚠️ | ✅ |
| stakeholder_briefing      | 🚫 | ⚠️ | ✅ | ⚠️ | 🚫 | ⚠️ | ✅ |

## ⚠️ 셀의 조건 메모 (사용자 확인 시 참조)

| capability × purpose | 조건/메모 |
|---|---|
| research_web × planning/design | 1차 문헌 보강이 *명시적으로 필요한* 기획·설계에서만 |
| summarize_long_doc × design | 입력 문서 분량이 클 때 요구사항 추출 보조용 |
| cite_management × delivery | 외부 인용이 들어가는 사용자 문서·릴리스 노트에 한정 |
| source_validation × planning | 전략의 근거가 외부 자료일 때 |
| data_cleaning × development/testing | 테스트 데이터 정제 한정 |
| statistical_analysis × research | 정량 리서치 일부일 때 |
| statistical_analysis × planning/testing | 우선순위 점수·부하 테스트 통계 한정 |
| chart_authoring × research/design/testing | 결과 시각화 보조 |
| insight_extraction × research/design | 1차 자료에서 design 인사이트 추출 |
| critique × research | 리서치 결론의 자기-검토 보조 |
| critique × development/delivery | 코드/문서 비평 |
| fact_check × design/testing/delivery | 외부 사실이 포함될 때 |
| strategy_drafting × analysis/design/delivery | 권고안 작성 보조 |
| prioritization × analysis | 인사이트 우선순위화 |
| prioritization × design/development/delivery | 작업 우선순위·릴리스 우선순위 |
| risk_analysis × research/development/delivery | 도메인 리스크 식별 |
| requirements_elicitation × research/testing | 사용자 인터뷰·테스트 시나리오 |
| architecture_design × planning/development | 기획 단계 아키텍처 후보 검토 / 구현 단계 미세 조정 |
| ui_wireframe × planning/development | 화면 합의·구현 단계 보조 |
| api_design × development/testing/delivery | 구현·계약 테스트·사용 문서 |
| trade_off_analysis × research/development/testing/delivery | 의사결정이 분산된 단계 |
| code_python × research/analysis/delivery | 데이터 처리 스크립트·자동화 한정 |
| code_typescript_js/code_general × analysis | 분석 자동화 한정 |
| code_review × design | 설계의 코드 영향 점검 |
| unit_test_author × development | 개발팀이 직접 작성하는 경우 |
| integration_test_author × development/delivery | 개발 또는 배포 직전 |
| defect_triage × planning/design/development | 결함 우선순위가 영향을 줄 때 |
| docs_authoring × research/development | 내부 문서 작성 |
| release_packaging × development/testing | 빌드/QA 산출물 패키징 |
| stakeholder_briefing × analysis/design/testing | 중간 의사결정 브리핑 |

## 커버리지 검증 — 부록 A 시나리오

부록 A의 3팀 Mission 구성에서, 각 팀이 보유한 capability가 *그 팀 Purpose에서 🚫가 아닌지* 확인:

### Team A (purpose=research)
- researcher_01: research_web ✅, summarize_long_doc ✅, cite_management ✅
- data_curator: data_cleaning ✅, source_validation ✅
- citation_checker: fact_check ✅, cite_management ✅
→ 🚫 없음. 통과.

### Team B (purpose=analysis)
- market_analyst: statistical_analysis ✅, chart_authoring ✅, insight_extraction ✅
- insight_reviewer: critique ✅, fact_check ✅
→ 🚫 없음. 통과.

### Team C (purpose=planning 또는 delivery)
- strategist: strategy_drafting ✅(planning), prioritization ✅
- reviewer: critique ✅, risk_analysis ✅
- (delivery 단계 추가 시) docs_authoring ✅, stakeholder_briefing ✅
→ 🚫 없음. 통과.

## 검증 — 소프트웨어 프로젝트형 시나리오

design → development → testing → delivery 4-team Mission:

### Team Design (purpose=design)
- architect: architecture_design ✅, api_design ✅, trade_off_analysis ✅
- requirements_analyst: requirements_elicitation ✅, critique ✅
→ 🚫 없음. 통과.

### Team Development (purpose=development)
- backend_dev: code_python ✅, debugging ✅, code_review ✅
- frontend_dev: code_typescript_js ✅, code_review ✅
→ 🚫 없음. 통과.

### Team Testing (purpose=testing)
- qa_engineer: unit_test_author ✅, integration_test_author ✅, defect_triage ✅
- perf_engineer: statistical_analysis ⚠️(부하 통계), debugging ✅
→ ⚠️ 1건. 사용자 확인 후 통과.

### Team Delivery (purpose=delivery)
- release_manager: release_packaging ✅, docs_authoring ✅
- comms_lead: stakeholder_briefing ✅
→ 🚫 없음. 통과.

## DoD 체크

- [x] 30 × 7 = 210셀 모두 채워짐
- [x] 부록 A 3팀 Mission에서 🚫 capability가 잘못된 팀에 포함되지 않음 (자동 통과)
- [x] 소프트웨어 4-team Mission에서 ⚠️ 1건 외 🚫 없음 (확인 후 통과)
- [x] ⚠️ 셀별 조건 메모 작성 완료
