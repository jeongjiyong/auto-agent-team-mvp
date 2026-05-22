# v1.1 CHANGELOG

> v1.0 → v1.1 (개발 중). Product_Plan_v1.1.md 기준.

## v1.1-W1 (실 LLM 통합 마무리 + 응답 정규화)

### Added
- `runtime/response_parser.py` — LLM 응답 파서. 5종 케이스 모두 추출:
  - Pure JSON (`{"frontmatter":..., "body_md":...}`)
  - Fenced JSON (```` ```json ... ``` ````)
  - .wd.md 그대로 (`---\n...\n---\n\n# ...`)
  - Markdown only (frontmatter 없음 → 빈 dict + 전체 텍스트)
  - 깨진 응답 (trailing comma·single quote 등 tolerant JSON 복구)
  - 완전 실패 → fallback (publish_wd가 검증으로 failed 발행)

- `runtime/llm_call_with_retry.py` — call_with_retry()
  - 1차 호출 후 parse 실패하면 system_prompt에 STRICT FORMAT 강조문 추가해 1회 재시도
  - 두 번 모두 실패 시 fallback (raw text를 body로) — 후속 단계가 자연스럽게 failed 처리

- `tests/test_response_parser.py` — 6 fixture 회귀 (정상/fenced/wd_md/md_only/broken/garbage)
- `tests/test_retry.py` — 3 케이스 (1차 fail→2차 ok / 1차 ok / 두 번 모두 fail)

### Verified
- response_parser: **6/6 통과**
- call_with_retry: **3/3 통과**

### Integration Point (v1.0 코드에 통합 시)
```python
# runtime/common.py 의 llm_call 안에서:
from .response_parser import parse
from .llm_call_with_retry import call_with_retry

def llm_call(self, handle, role_id, system_prompt, user_prompt, tools=None, output_schema=None):
    self.budget.check_before_call()
    res = call_with_retry(self.llm, role_id, system_prompt, user_prompt, tools, output_schema)
    # budget·handle 토큰 누적
    handle.tokens += res.tokens_in + res.tokens_out
    handle.cost_usd += res.cost_usd
    self.budget.record_raw(res.tokens_in + res.tokens_out, res.cost_usd)
    return res   # (caller가 res.parsed.frontmatter / res.parsed.body_md 사용)
```

### Known Pending
- v0.X/runtime/ 파일들이 `git push` 누락되어 마운트에서 안 보임 → 사용자가 PC에서
  `git status` → 누락 파일 확인 → `git add v0.* v1.* && git commit && git push` 보강 필요
- 통합은 v0.X 코드가 들어온 뒤 진행. v1.1 모듈은 완전히 독립이라 영향 없음.

### Next Up (W2 ~ W6)
- W2: L2 LLM 보조 (closed set 강제 유지)
- W3: deliverable export (docx/pdf/pptx)
- W4: 본인 실 시나리오 #1
- W5: CLI UX (`agent-team` 글로벌 명령)
- W6: 시나리오 #2 + v1.1.0 tag
