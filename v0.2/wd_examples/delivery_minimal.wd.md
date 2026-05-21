---
doc_id: release_v0_1_payment_gateway
version: 1
status: final
created_at: "2026-05-22T14:00:00Z"
updated_at: "2026-05-22T15:00:00Z"
producer:
  team_id: team_delivery
  role_id: release_manager_01
  task_id: task_release_1
consumers: []
inputs:
  - doc_id: test_psp_adapter_module
    version: 1
purpose: delivery
artifacts:
  - kind: file
    ref: "build/payment-gateway-0.1.0.tar.gz"
    label: "릴리스 아카이브"
  - kind: file
    ref: "CHANGELOG.md"
    label: "변경 로그"
rules_applied:
  - base.schema_conformance
  - base.reviewer_required
  - base.observability
schema_ref: wd_v1_md.schema.json
hash: "071829a3b4c5d6e7f80910213243546576879889aabbccddeeff112233445566"
---

# 결제 게이트웨이 v0.1 베타 릴리스

> VN 베타 환경에 결제 게이트웨이 v0.1을 배포한다. PSP 두 곳 통합, conditional pass 결함 2건은 v0.1.1에서 처리 예정.

## Overview

결제 게이트웨이 v0.1은 VN 베타에서 Primary/Failover 두 PSP를 지원하며, PCI-DSS 준수 환경에 배포된다. 기본 통화는 VND이며, 거래 멱등성은 `transaction_ref` 헤더를 통해 강제된다.

## Usage

`POST /payments` 엔드포인트에 `transaction_ref`(멱등 키 포함)와 `amount`, `currency=VND`를 전달한다. 응답 latency p99 < 500ms를 보장한다. 실패 시 PSP 측 응답 코드와 사유가 본문에 포함되며, 동일 `transaction_ref`로 재요청 시 멱등 처리된다.

## Release Notes

Added: PSPAdapter 추상, 정책 라우터, append-only 트랜잭션 로그. Known: BUG-241(retry 백오프), BUG-242(failover 원복). 두 결함은 다음 마이너 v0.1.1에서 수정 예정.
