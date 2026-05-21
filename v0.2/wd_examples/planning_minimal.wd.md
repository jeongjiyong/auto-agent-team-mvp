---
doc_id: entry_strategy_sea_payment
version: 2
status: final
created_at: "2026-05-21T11:00:00Z"
updated_at: "2026-05-21T12:00:00Z"
producer:
  mission_id: m_sea_payment_2026q3
  team_id: team_planning
  role_id: strategist
  task_id: task_c2
consumers: []
inputs:
  - doc_id: analysis_report_sea_payment
    version: 1
purpose: planning
options:
  - name: "VN→ID 2단계"
    pros: ["risk 분산", "현지 인사이트 누적"]
    cons: ["초기 매출 더딤"]
  - name: "ID 단독 진입"
    pros: ["시장 규모 즉시 흡수"]
    cons: ["규제 지연 위험 큼", "초기 비용 ↑"]
  - name: "TH 단독 진입"
    pros: ["인프라 성숙"]
    cons: ["성장 여지 제한"]
risks:
  - risk: "VN 베타 지표 미달 시 ID 진입 지연"
    likelihood: medium
    impact: high
    mitigation: "Quarter 단위 KPI 게이트, fallback로 TH 우회 진입 검토"
  - risk: "ID 규제 변경"
    likelihood: low
    impact: high
    mitigation: "현지 법무·핀테크 협회 채널 상시 유지"
rules_applied:
  - base.cite_sources
  - base.no_fabrication
  - base.schema_conformance
  - base.reviewer_required
schema_ref: wd_v1_md.schema.json
hash: c3d4e5f6071829a3b4c5d6e7f8091021324354657687989aabbccddeeff11223
---

# 동남아 결제 시장 진입 전략 권고

> VN을 거점으로 ID로 확장하는 2단계 진입안을 우선 권고. ID 단독 대비 risk-adjusted ROI 우위.

## Goals

- 2026 Q4 내 VN 베타 런칭
- 2027 H1 ID 정식 진입
- 3년 내 누적 GMV $X 이상

## Recommendation

VN→ID 2단계 안을 권고한다. VN 베타 단계에서 운영 리스크를 흡수한 뒤 ID 진입에 자본을 집중하는 것이 risk-adjusted ROI 관점에서 가장 유리하다. TH 단독 진입은 fallback 옵션으로만 유지한다.
