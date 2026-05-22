"""v1.1 W1 — response_parser 회귀 테스트.

깨진 응답 5+종을 모두 추출해야 함. 실행:
    cd v1.1
    python3 -B tests/test_response_parser.py
"""
from __future__ import annotations
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # v1.1/ 을 path에

from runtime.response_parser import parse, reinforce_prompt_for_retry


FIXTURES = {
    "normal_json": (
        '{\n'
        '  "frontmatter": {"sources": [{"title": "X", "url": "https://x"}]},\n'
        '  "body_md": "# Title\\n\\n> Summary.\\n\\n## Scope\\n범위.\\n\\n## Methodology\\n방법.\\n\\n## Findings\\n- f1\\n\\n## Gaps\\n- g1\\n"\n'
        '}'
    ),
    "fenced_json": (
        '여기 결과입니다:\n'
        '```json\n'
        '{"frontmatter": {"sources": []}, "body_md": "# T\\n\\n> S\\n\\n## Scope\\n.\\n## Methodology\\n.\\n## Findings\\n- f\\n## Gaps\\n- g\\n"}\n'
        '```\n'
    ),
    "wd_md_format": (
        '---\n'
        'sources:\n'
        '  - title: "X"\n'
        '    url: "https://x"\n'
        '---\n'
        '\n'
        '# 동남아 결제 리서치\n'
        '\n'
        '> 1차 자료 수집.\n'
        '\n'
        '## Scope\nVN/ID/TH/PH.\n\n## Methodology\n공식 문서.\n\n## Findings\n- f1\n\n## Gaps\n- g1\n'
    ),
    "markdown_only": (
        '# 동남아 결제 리서치\n'
        '\n'
        '> 자료 수집 완료.\n'
        '\n'
        '## Scope\n4개국.\n\n## Methodology\n1차 자료.\n\n## Findings\n- VN QR 보급 빠름.\n\n## Gaps\n- 라오스 제외.\n'
    ),
    "broken_trailing_comma": (
        '{"frontmatter": {"sources": [],}, "body_md": "# T\\n> S\\n## Scope\\n.\\n## Methodology\\n.\\n## Findings\\n-f\\n## Gaps\\n-g\\n",}'
    ),
    "garbage_text": (
        "I'm sorry, I cannot complete this task without more information."
    ),
}


# 각 fixture에 대한 기대 결과
EXPECTATIONS = {
    # (strategy, ok, body_keyword, has_sources_in_frontmatter)
    "normal_json":           ("pure_json",     True,  "Title",  True),
    "fenced_json":           ("fenced_json",   True,  "T",      True),
    "wd_md_format":          ("wd_md",         True,  "동남아", True),
    "markdown_only":         ("markdown_only", True,  "동남아", False),
    "broken_trailing_comma": ("pure_json",     True,  "T",      True),
    "garbage_text":          ("fallback_raw",  False, None,     False),
}


def run():
    failed = 0
    print(f"=== response_parser 회귀 ({len(FIXTURES)} fixtures) ===\n")
    for name, text in FIXTURES.items():
        r = parse(text)
        exp_strategy, exp_ok, exp_body_kw, exp_has_sources = EXPECTATIONS[name]
        # 검증
        strategy_ok = (r.strategy == exp_strategy)
        ok_ok = (r.ok == exp_ok)
        body_ok = (exp_body_kw is None or exp_body_kw in r.body_md)
        sources_ok = True if not exp_has_sources else (
            isinstance(r.frontmatter, dict) and "sources" in r.frontmatter
        )
        all_ok = strategy_ok and ok_ok and body_ok and sources_ok
        mark = "OK" if all_ok else "FAIL"
        print(f"[{mark}] {name}")
        print(f"   strategy={r.strategy} (expected {exp_strategy})  match={strategy_ok}")
        print(f"   ok={r.ok} (expected {exp_ok})  match={ok_ok}")
        print(f"   body contains '{exp_body_kw}' = {body_ok}")
        print(f"   frontmatter keys: {list(r.frontmatter.keys()) if r.frontmatter else '(empty)'}")
        print(f"   body preview: {r.body_md[:60]!r}")
        print()
        if not all_ok:
            failed += 1

    print("=" * 50)
    print(f"통과: {len(FIXTURES) - failed} / 실패: {failed} / 총 {len(FIXTURES)}")

    # 재시도 보강문 검증
    print("\n=== reinforce_prompt_for_retry ===")
    rp = reinforce_prompt_for_retry("Make a research WD.")
    has_strict = "STRICT OUTPUT FORMAT" in rp and "frontmatter" in rp
    print(f"STRICT 강조문 포함: {has_strict}")
    if not has_strict:
        failed += 1
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(run())
