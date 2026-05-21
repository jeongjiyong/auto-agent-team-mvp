---
doc_id: dev_psp_adapter_module
version: 1
status: final
created_at: "2026-05-21T15:00:00Z"
updated_at: "2026-05-21T17:30:00Z"
producer:
  team_id: team_development
  role_id: backend_dev_01
  task_id: task_dev_1
consumers: [task_test_1]
inputs:
  - doc_id: design_payment_gateway_v1
    version: 1
purpose: development
tests:
  added:
    - test_psp_adapter_primary_success
    - test_psp_adapter_failover
    - test_router_idempotency
    - test_router_psp_switch_on_500
  passing: true
artifacts:
  - kind: code
    ref: "src/psp/adapter.py"
    label: "PSPAdapter 추상"
  - kind: code
    ref: "src/psp/router.py"
    label: "정책 라우터"
rules_applied:
  - base.schema_conformance
  - base.reviewer_required
  - base.tool_allowlist
  - base.no_secret_leak
schema_ref: wd_v1_md.schema.json
hash: e5f6071829a3b4c5d6e7f8091021324354657687989aabbccddeeff112233445
---

# PSP 어댑터 모듈 구현

> Primary/Failover 두 PSP 어댑터와 정책 라우터를 구현했다. 테스트 커버리지 88%.

## Scope

PSPAdapter 추상 클래스, Primary/Failover 두 구현체, 정책 라우터, 통합 인터페이스까지를 본 모듈에 포함한다.

## Implementation Notes

Python 3.12 기반, FastAPI 라우팅을 사용한다. 외부 호출은 `httpx.AsyncClient`이며 재시도는 exponential backoff. 트랜잭션 식별자는 ULID로 발급하고, 멱등성은 `(psp_id, transaction_ref)` 복합 키로 보장한다.

## Known Issues

- PSP 측 응답이 4xx 일 때의 retry 정책이 보수적이다. Test 팀의 부하 테스트 후 조정 예정.
