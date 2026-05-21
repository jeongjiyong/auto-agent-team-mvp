---
doc_id: research_pack_sea_payment
version: 1
status: final
created_at: "2026-05-21T09:00:00Z"
updated_at: "2026-05-21T09:30:00Z"
producer:
  mission_id: m_sea_payment_2026q3
  team_id: team_research
  role_id: researcher_01
  task_id: task_a4
consumers: [task_b1]
inputs: []
purpose: research
sources:
  - title: "Bank Indonesia Payment System Report 2024"
    url: "https://www.bi.go.id/example"
    accessed_at: "2026-05-20T12:00:00Z"
  - title: "BOT Payment Statistics 2025"
    url: "https://www.bot.or.th/example"
    accessed_at: "2026-05-20T13:00:00Z"
rules_applied:
  - base.cite_sources
  - base.no_fabrication
  - base.schema_conformance
schema_ref: wd_v1_md.schema.json
hash: a1b2c3d4e5f60718293a4b5c6d7e8f90112233445566778899aabbccddeeff00
---

# 동남아 결제 시장 1차 리서치 팩

> 베트남·인도네시아·태국·필리핀 결제 시장의 규제·점유율·사용 행태를 1차 자료 위주로 정리.

## Scope

VN/ID/TH/PH 4개국을 대상으로, 2023~2025년 결제 규제, 톱5 사업자, 사용자 행태를 조사한다.

## Methodology

각국 중앙은행 및 핀테크 협회의 공식 문서를 1차 자료로 삼고, 시장 점유율 수치는 공개 보고서들 사이의 교차 검증을 통해 확정한다.

## Findings

- VN/ID는 QR 기반 instant payment 보급이 빠르고 정부 인프라가 표준을 주도한다.
- TH PromptPay 사용자 비중이 성인 인구의 80%를 상회한다.
- PH는 e-wallet 양강(GCash/Maya)이 시장의 상당 비중을 점유한다.

## Gaps

- 라오스/캄보디아 데이터는 본 리서치 범위에서 제외됨.
- 각국 가맹점 수수료 구조는 공개 데이터 부족으로 미확인.
