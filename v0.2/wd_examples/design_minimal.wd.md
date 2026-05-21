---
doc_id: design_payment_gateway_v1
version: 1
status: final
created_at: "2026-05-21T13:00:00Z"
updated_at: "2026-05-21T13:45:00Z"
producer:
  team_id: team_design
  role_id: architect_01
  task_id: task_d1
consumers: [task_dev_1]
inputs:
  - doc_id: entry_strategy_sea_payment
    version: 2
purpose: design
requirements:
  functional:
    - "VND 결제 승인/취소/환불"
    - "PSP 2개 이상과 통합 (Primary + Failover)"
    - "거래 멱등성 보장"
  non_functional:
    - "p99 latency < 500ms"
    - "99.9% 가용성"
    - "PCI-DSS 준수"
artifacts:
  - kind: diagram
    ref: "gateway_components_v1.svg"
    label: "컴포넌트 다이어그램"
rules_applied:
  - base.schema_conformance
  - base.reviewer_required
schema_ref: wd_v1_md.schema.json
hash: d4e5f6071829a3b4c5d6e7f80910213243546576879889aabbccddeeff112233
---

# 결제 게이트웨이 v1 아키텍처 설계

> VN 베타용 결제 게이트웨이 모듈 구조와 외부 PSP 통합 인터페이스를 정의.

## Options

- 동기 호출 + 외부 콜백
- 메시지 큐 기반 비동기 처리
- PSP 어댑터 추상 + 정책 라우터

## Chosen Design

PSP 어댑터 추상 + 정책 라우터를 선택한다. 트랜잭션 로그는 append-only DB에 보관하고, 외부 PSP의 콜백은 webhook 정규화 어댑터를 경유해 들어오게 한다. 이로써 PSP 교체·추가 시 라우터 규칙만 갱신하면 된다.

## Trade-offs

- 정책 라우터 도입으로 초기 복잡도가 증가하지만, PSP 교체·추가 비용이 크게 줄어든다.
- 비동기 처리 대신 동기를 채택했다. 라이브 결제 UX 일관성이 우선 가치이며, 비동기 도입은 v2 이후에 재검토한다.
