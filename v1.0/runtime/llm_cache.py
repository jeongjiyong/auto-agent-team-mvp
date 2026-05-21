"""LLM 응답 캐시 — 입력 hash 기반.

목적:
  · 개발 중 같은 입력 반복 호출 시 LLM 비용 절감
  · 결정적 테스트 (캐시 채워두면 LLM 비결정성을 제거 가능)

스토리지: SQLite (path 지정) 또는 in-memory.
"""
from __future__ import annotations
import json
import os
import sqlite3
from datetime import datetime, timezone

from .llm_client import LLMResult


_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_cache (
    request_hash TEXT PRIMARY KEY,
    provider     TEXT NOT NULL,
    model        TEXT NOT NULL,
    text         TEXT NOT NULL,
    tokens_in    INTEGER NOT NULL,
    tokens_out   INTEGER NOT NULL,
    latency_ms   INTEGER NOT NULL,
    cost_usd     REAL    NOT NULL,
    created_at   TEXT    NOT NULL
);
"""


class LLMCache:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.con = sqlite3.connect(db_path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(_SCHEMA)

    def get(self, request_hash: str) -> LLMResult | None:
        row = self.con.execute(
            "SELECT * FROM llm_cache WHERE request_hash=?",
            (request_hash,),
        ).fetchone()
        if not row:
            return None
        return LLMResult(
            text=row["text"],
            tokens_in=row["tokens_in"],
            tokens_out=row["tokens_out"],
            latency_ms=row["latency_ms"],
            cost_usd=row["cost_usd"],
            provider=row["provider"],
            model=row["model"],
            request_hash=row["request_hash"],
            cache_hit=True,
        )

    def put(self, request_hash: str, result: LLMResult) -> None:
        self.con.execute(
            "INSERT OR REPLACE INTO llm_cache(request_hash, provider, model, text, "
            "tokens_in, tokens_out, latency_ms, cost_usd, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (request_hash, result.provider, result.model, result.text,
             result.tokens_in, result.tokens_out, result.latency_ms, result.cost_usd,
             datetime.now(timezone.utc).isoformat()),
        )
        self.con.commit()

    def stats(self) -> dict:
        row = self.con.execute(
            "SELECT COUNT(*) as n, SUM(tokens_in+tokens_out) as toks, SUM(cost_usd) as cost "
            "FROM llm_cache"
        ).fetchone()
        return {"entries": row["n"] or 0,
                "tokens_total": row["toks"] or 0,
                "cost_usd_total": row["cost"] or 0.0}

    def close(self):
        self.con.close()
