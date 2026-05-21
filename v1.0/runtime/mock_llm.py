"""Deterministic mock LLM for v0.3 PoC.

실제 LLM 호출 없이 *결정적*인 응답을 만든다. 시드와 입력 hash 기반.
v0.4+ 에서 실제 LLM 어댑터로 교체될 수 있음.
"""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass


@dataclass
class LLMResult:
    text: str
    tokens_in: int
    tokens_out: int
    tool_calls: list[dict]    # [{name, args, result}]


class MockLLM:
    def __init__(self, role_id: str, role_responses: dict | None = None):
        """role_responses: {role_id: response_template_dict} — fixture로 결과 고정 가능."""
        self.role_id = role_id
        self.role_responses = role_responses or {}

    def call(self, system_prompt: str, user_prompt: str,
             tools: list, output_schema: dict | None = None) -> LLMResult:
        # 1. 결정적 토큰 카운트
        in_text = system_prompt + "\n" + user_prompt
        tokens_in = max(1, len(in_text) // 4)
        # 2. 결정적 응답: role별 fixture가 있으면 그것, 아니면 디폴트 더미
        if self.role_id in self.role_responses:
            payload = self.role_responses[self.role_id]
        else:
            payload = {
                "ack": f"[mock {self.role_id}] processed {len(in_text)} chars",
                "echo_input_hash": hashlib.sha256(in_text.encode()).hexdigest()[:16],
            }
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        tokens_out = max(1, len(text) // 4)
        return LLMResult(text=text, tokens_in=tokens_in, tokens_out=tokens_out, tool_calls=[])
