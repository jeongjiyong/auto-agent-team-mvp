"""llm_call_with_retry — v1.1 W1-T2.

CommonRuntime.llm_call 을 감싸서 응답 정규화·1회 재시도까지 처리.
common.py 가 들어오면 한 줄로 통합:
    from .llm_call_with_retry import call_with_retry
    result, parsed = call_with_retry(self.llm, role_id, system, user, tools, output_schema)

publish_wd는 parsed.frontmatter / parsed.body_md 를 그대로 사용.
parsed.ok == False 이면 publish_wd가 스키마 검증으로 failed WD로 발행하므로
auto-cascade·재실행에서 자연스럽게 잡힌다.
"""
from __future__ import annotations
from dataclasses import dataclass

from .response_parser import parse, ParseResult, reinforce_prompt_for_retry


@dataclass
class CallWithRetryResult:
    raw_text: str
    parsed: ParseResult
    tokens_in: int
    tokens_out: int
    cost_usd: float
    retries: int           # 0 또는 1
    provider: str
    model: str


def call_with_retry(llm_client, role_id: str,
                    system_prompt: str, user_prompt: str,
                    tools=None, output_schema=None,
                    max_retries: int = 1) -> CallWithRetryResult:
    """LLMClient.call() 을 호출하고, parse 실패 시 max_retries만큼 system_prompt를 강화해 재호출."""
    tokens_in = tokens_out = 0
    cost_usd = 0.0
    retries = 0
    res = llm_client.call(system=system_prompt, user=user_prompt,
                          tools=tools, output_schema=output_schema, role_id=role_id)
    tokens_in += res.tokens_in
    tokens_out += res.tokens_out
    cost_usd += res.cost_usd
    parsed = parse(res.text)

    while not parsed.ok and retries < max_retries:
        retries += 1
        # user_prompt 끝에 STRICT 강조문 추가
        reinforced = reinforce_prompt_for_retry(user_prompt)
        res = llm_client.call(system=system_prompt, user=reinforced,
                              tools=tools, output_schema=output_schema, role_id=role_id)
        tokens_in += res.tokens_in
        tokens_out += res.tokens_out
        cost_usd += res.cost_usd
        parsed = parse(res.text)

    return CallWithRetryResult(
        raw_text=res.text, parsed=parsed,
        tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost_usd,
        retries=retries,
        provider=res.provider, model=res.model,
    )
