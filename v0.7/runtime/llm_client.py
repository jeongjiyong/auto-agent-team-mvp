"""LLM Provider 추상 + 실 provider 구현.

Providers:
  - MockProvider     — fixture YAML 기반 (개발·회귀)
  - AnthropicProvider — Claude API
  - OpenAIProvider    — OpenAI API

설계 원칙:
  · CommonRuntime은 LLMClient 한 곳만 안다. provider 교체는 LLMClient 생성 시.
  · 모든 provider는 동일한 LLMResult를 반환한다 (token count, latency, cost USD).
  · API 키가 없는 환경에서도 mock fallback으로 시스템 의미는 그대로 검증 가능.
"""
from __future__ import annotations
import hashlib
import json
import os
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


# ─────────────────────────────────────────────
# 가격표 (per 1M tokens, USD). 2026-05 기준 추정.
# 실 운영에서는 provider/모델별 최신 가격으로 갱신.
# ─────────────────────────────────────────────
PRICING = {
    "anthropic": {
        "claude-opus-4-6":        {"in": 15.0,  "out": 75.0},
        "claude-sonnet-4-6":      {"in": 3.0,   "out": 15.0},
        "claude-haiku-4-5-20251001": {"in": 0.80, "out": 4.0},
    },
    "openai": {
        "gpt-4o":                 {"in": 2.5,   "out": 10.0},
        "gpt-4o-mini":            {"in": 0.15,  "out": 0.60},
    },
    "mock": {
        "mock-1":                 {"in": 0.0,   "out": 0.0},
    },
}


@dataclass
class LLMResult:
    text: str
    tokens_in: int
    tokens_out: int
    latency_ms: int
    cost_usd: float
    provider: str
    model: str
    tool_calls: list[dict] = field(default_factory=list)
    cache_hit: bool = False
    request_hash: str = ""
    billing_mode: str = "api_key"     # api_key | oauth | subscription

    @staticmethod
    def compute_cost(provider: str, model: str, tokens_in: int, tokens_out: int,
                     billing_mode: str = "api_key") -> float:
        """billing_mode='subscription' 이면 0 (정액제 — 별도 청구 없음).
           api_key/oauth는 PAYG 가격으로 계산."""
        if billing_mode == "subscription":
            return 0.0
        p = PRICING.get(provider, {}).get(model)
        if not p:
            return 0.0
        return (tokens_in / 1_000_000) * p["in"] + (tokens_out / 1_000_000) * p["out"]


def request_hash(provider: str, model: str, system: str, user: str) -> str:
    payload = json.dumps({"p": provider, "m": model, "s": system, "u": user},
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# ─────────────────────────────────────────────
# Provider abstract
# ─────────────────────────────────────────────
class LLMProvider(ABC):
    name: str = "abstract"
    model: str = ""

    @abstractmethod
    def call(self, *, system: str, user: str,
             tools: list | None = None,
             output_schema: dict | None = None,
             role_id: str | None = None) -> LLMResult: ...


# ─────────────────────────────────────────────
# MockProvider — fixture 기반 (v0.3~v0.6과 호환)
# ─────────────────────────────────────────────
class MockProvider(LLMProvider):
    name = "mock"
    model = "mock-1"

    def __init__(self, role_responses: dict | None = None):
        self.role_responses = role_responses or {}

    def call(self, *, system: str, user: str,
             tools: list | None = None,
             output_schema: dict | None = None,
             role_id: str | None = None) -> LLMResult:
        t0 = time.perf_counter()
        in_text = system + "\n" + user
        tokens_in = max(1, len(in_text) // 4)
        if role_id and role_id in self.role_responses:
            payload = self.role_responses[role_id]
        else:
            payload = {
                "ack": f"[mock {role_id}] processed {len(in_text)} chars",
                "echo_input_hash": hashlib.sha256(in_text.encode()).hexdigest()[:16],
            }
        text = json.dumps(payload, ensure_ascii=False, indent=2)
        tokens_out = max(1, len(text) // 4)
        latency = int((time.perf_counter() - t0) * 1000)
        return LLMResult(
            text=text, tokens_in=tokens_in, tokens_out=tokens_out,
            latency_ms=latency, cost_usd=0.0,
            provider=self.name, model=self.model,
            request_hash=request_hash(self.name, self.model, system, user),
        )


# ─────────────────────────────────────────────
# AnthropicProvider — 실 Claude API
# 실 호출은 anthropic SDK 또는 직접 HTTP. 키 없으면 명확히 에러.
# ─────────────────────────────────────────────
class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider.

    auth_mode:
      · "api_key"     — PAYG (ANTHROPIC_API_KEY). 토큰당 청구.
      · "oauth"       — Claude.ai/Claude Code OAuth 토큰 (CLAUDE_CODE_OAUTH_TOKEN
                        또는 ANTHROPIC_AUTH_TOKEN). PAYG 청구는 동일.
      · "subscription"— 정액 요금제(Pro/Team/Enterprise 구독). OAuth 토큰 사용,
                        cost_usd=0 (구독 안에서 처리). 토큰은 quota 추적용으로만 기록.
    """
    name = "anthropic"

    def __init__(self, *,
                 auth_mode: str = "api_key",
                 api_key: str | None = None,
                 auth_token: str | None = None,
                 model: str = "claude-sonnet-4-6",
                 max_tokens: int = 4000):
        self.auth_mode = auth_mode
        self.model = model
        self.max_tokens = max_tokens

        if auth_mode == "api_key":
            self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
            self.auth_token = None
            if not self.api_key:
                raise RuntimeError(
                    "ANTHROPIC_API_KEY가 설정되지 않음 (auth_mode=api_key). "
                    "키를 제공하거나 auth_mode='oauth'/'subscription' + auth_token으로 전환하세요."
                )
        elif auth_mode in ("oauth", "subscription"):
            self.auth_token = (
                auth_token
                or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
                or os.environ.get("ANTHROPIC_AUTH_TOKEN")
            )
            self.api_key = None
            if not self.auth_token:
                raise RuntimeError(
                    f"OAuth 토큰이 설정되지 않음 (auth_mode={auth_mode}). "
                    "CLAUDE_CODE_OAUTH_TOKEN 또는 ANTHROPIC_AUTH_TOKEN를 제공하거나 "
                    "auth_mode='api_key' + ANTHROPIC_API_KEY로 전환하세요."
                )
        else:
            raise ValueError(f"Unknown auth_mode: {auth_mode}")

    def call(self, *, system: str, user: str,
             tools: list | None = None,
             output_schema: dict | None = None,
             role_id: str | None = None) -> LLMResult:
        t0 = time.perf_counter()
        try:
            import anthropic
            # SDK는 api_key 또는 auth_token 둘 다 지원
            if self.auth_mode == "api_key":
                client = anthropic.Anthropic(api_key=self.api_key)
            else:
                client = anthropic.Anthropic(auth_token=self.auth_token)
            resp = client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = "".join(block.text for block in resp.content if hasattr(block, "text"))
            tokens_in = resp.usage.input_tokens
            tokens_out = resp.usage.output_tokens
        except ImportError:
            import urllib.request
            payload = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            }
            headers = {
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            }
            if self.auth_mode == "api_key":
                headers["x-api-key"] = self.api_key
            else:
                headers["authorization"] = f"Bearer {self.auth_token}"
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode("utf-8"))
            text = "".join(blk.get("text", "") for blk in data.get("content", []))
            usage = data.get("usage", {})
            tokens_in = usage.get("input_tokens", 0)
            tokens_out = usage.get("output_tokens", 0)


        latency = int((time.perf_counter() - t0) * 1000)
        cost = LLMResult.compute_cost(self.name, self.model, tokens_in, tokens_out,
                                       billing_mode=self.auth_mode)
        return LLMResult(
            text=text, tokens_in=tokens_in, tokens_out=tokens_out,
            latency_ms=latency, cost_usd=cost,
            provider=self.name, model=self.model,
            request_hash=request_hash(self.name, self.model, system, user),
            billing_mode=self.auth_mode,
        )


# ─────────────────────────────────────────────
# LLMClient — 외부 진입점 (cache + provider)
# ─────────────────────────────────────────────
class LLMClient:
    def __init__(self, provider: LLMProvider, cache=None):
        self.provider = provider
        self.cache = cache

    def call(self, *, system: str, user: str,
             tools=None, output_schema=None, role_id=None) -> LLMResult:
        key = request_hash(self.provider.name, self.provider.model, system, user)
        if self.cache is not None:
            cached = self.cache.get(key)
            if cached is not None:
                cached.cache_hit = True
                return cached
        result = self.provider.call(system=system, user=user, tools=tools,
                                     output_schema=output_schema, role_id=role_id)
        if self.cache is not None:
            self.cache.put(key, result)
        return result


# ─────────────────────────────────────────────
# Factory
# ─────────────────────────────────────────────
def make_default_client(role_responses=None, provider_name=None,
                        auth_mode=None, cache=None) -> LLMClient:
    chosen = provider_name or os.environ.get("LLM_PROVIDER")
    if not chosen:
        if (os.environ.get("ANTHROPIC_API_KEY")
                or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
                or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
            chosen = "anthropic"
        elif os.environ.get("OPENAI_API_KEY"):
            chosen = "openai"
        else:
            chosen = "mock"
    if chosen == "mock":
        return LLMClient(MockProvider(role_responses or {}), cache=cache)
    if chosen == "anthropic":
        mode = auth_mode or os.environ.get("LLM_AUTH_MODE")
        if not mode:
            if (os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
                    or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
                mode = "subscription"
            else:
                mode = "api_key"
        return LLMClient(AnthropicProvider(auth_mode=mode), cache=cache)
    if chosen == "openai":
        mode = auth_mode or os.environ.get("LLM_AUTH_MODE") or "api_key"
        return LLMClient(OpenAIProvider(auth_mode=mode), cache=cache)
    raise ValueError(f"Unknown provider: {chosen}")
