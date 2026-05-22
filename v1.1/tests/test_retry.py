"""v1.1 W1-T2 — call_with_retry 회귀.

가짜 LLMClient를 만들어 깨진 응답 후 정상 응답을 주는 시나리오 검증.
"""
from __future__ import annotations
import os, sys
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from runtime.llm_call_with_retry import call_with_retry


@dataclass
class FakeLLMResult:
    text: str
    tokens_in: int = 100
    tokens_out: int = 50
    cost_usd: float = 0.001
    provider: str = "fake"
    model: str = "fake-1"
    cache_hit: bool = False


class FakeLLMClient:
    """N번째 호출에서 N번째 응답 반환."""
    def __init__(self, responses):
        self.responses = list(responses)
        self.idx = 0
    def call(self, **kwargs):
        text = self.responses[min(self.idx, len(self.responses) - 1)]
        self.idx += 1
        return FakeLLMResult(text=text)


def case_first_fail_second_ok():
    """1차 호출은 깨진 응답, 재시도는 정상."""
    bad = "I cannot do this."
    good = '{"frontmatter": {"sources":[]}, "body_md": "# T\\n> S\\n## Scope\\n.\\n## Methodology\\n.\\n## Findings\\n- f\\n## Gaps\\n- g\\n"}'
    fake = FakeLLMClient([bad, good])
    r = call_with_retry(fake, "role", "sys", "user", max_retries=1)
    return (r.retries == 1
            and r.parsed.ok
            and r.tokens_in == 200       # 2 calls × 100
            and r.tokens_out == 100
            and "T" in r.parsed.body_md)


def case_first_ok_no_retry():
    good = '{"frontmatter": {"sources":[]}, "body_md": "# T\\n> S\\n## Scope\\n.\\n## Methodology\\n.\\n## Findings\\n- f\\n## Gaps\\n- g\\n"}'
    fake = FakeLLMClient([good])
    r = call_with_retry(fake, "role", "sys", "user", max_retries=1)
    return r.retries == 0 and r.parsed.ok and r.tokens_in == 100


def case_both_fail_returns_fallback():
    """두 번 모두 깨진 응답 → parsed.ok=False, retries=1."""
    fake = FakeLLMClient(["bad1", "bad2", "bad3"])
    r = call_with_retry(fake, "role", "sys", "user", max_retries=1)
    return (r.retries == 1
            and not r.parsed.ok
            and r.parsed.strategy == "fallback_raw"
            and r.tokens_in == 200)


def main():
    cases = [
        ("1차 fail → 2차 ok (retry 1회)", case_first_fail_second_ok),
        ("1차 ok (retry 0회)",               case_first_ok_no_retry),
        ("두 번 모두 fail (retry 후 fallback)", case_both_fail_returns_fallback),
    ]
    failed = 0
    print(f"=== call_with_retry 회귀 ({len(cases)} 케이스) ===\n")
    for name, fn in cases:
        try:
            ok = fn()
        except Exception as e:
            ok = False
            print(f"[FAIL] {name}: 예외 {e!r}")
            failed += 1
            continue
        print(f"[{'OK' if ok else 'FAIL'}] {name}")
        if not ok:
            failed += 1

    print("\n" + "=" * 50)
    print(f"통과: {len(cases) - failed} / 실패: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
