---
doc_id: analysis_report_sea_payment
version: 1
status: final
created_at: "2026-05-21T10:00:00Z"
updated_at: "2026-05-21T10:45:00Z"
producer:
  mission_id: m_sea_payment_2026q3
  team_id: team_analysis
  role_id: market_analyst
  task_id: task_b1
consumers: [task_c1]
inputs:
  - doc_id: research_pack_sea_payment
    version: 1
purpose: analysis
artifacts:
  - kind: table
    ref: "scoring_matrix_v1.csv"
    label: "국가별 진입 점수 행렬"
rules_applied:
  - base.cite_sources
  - base.no_fabrication
  - base.schema_conformance
  - base.reviewer_required
schema_ref: wd_v1_md.schema.json
hash: b2c3d4e5f6071829a3b4c5d6e7f80910213243546576879889aabbccddeeff11
---

# 동남아 결제 시장 진입 가능성 분석

> 리서치 팩 기반으로 4개국의 진입 매력도를 규제·경쟁·성장률 축으로 정량 비교.

## Data Summary

4개국 × 5개 변수(QR 보급률, e-wallet 점유율, 규제 명료성, 인구, GDP 성장률)를 결합한 데이터셋. 결측치는 0건.

## Methods

각 변수를 min-max 정규화한 뒤 가중 합산했고, 가중치는 *진입 비용 우선*과 *시장 매력도 우선* 두 시나리오로 sensitivity 분석을 병행했다.

## Insights

- ID는 시장 크기·성장률에서 압도적이나 규제 절차가 길다.
- TH는 인프라 성숙도가 높아 빠른 진입에 유리하나 점유율 확장 여지가 제한적이다.
- VN은 risk-adjusted score에서 가장 균형이 잡혀 있다.

## Caveats

- 각국 가맹점 수수료 변수는 데이터 부족으로 분석에서 제외됨.
- 환율 변동은 24개월 기준 평균으로 평활화.
