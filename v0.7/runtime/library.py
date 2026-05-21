"""Template Library — Blueprint 재사용 + 단순 벡터 검색 (PoC).

벡터 인덱스는 v0.5에서 sentence-transformers 등으로 강화 가능.
v0.4 PoC는 *해시 기반 유사도*(JSON 토큰화 자카드) 로 단순화 — 동작·인터페이스 입증만.
"""
from __future__ import annotations
import json
import hashlib
import re
from typing import Iterable

from runtime.lineage import LineageStore


def _tokens(s: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9_가-힣]+", (s or "").lower()))


class TemplateLibrary:
    def __init__(self, lineage: LineageStore):
        self.lin = lineage
        self.con = lineage.con

    def register(self, *, scope: str, purpose: str | None,
                 blueprint_json: str, origin_run_id: str | None,
                 tags: list[str]) -> str:
        tid = "tt_" + hashlib.sha256((blueprint_json + (purpose or "")).encode()).hexdigest()[:24]
        self.con.execute(
            "INSERT OR REPLACE INTO team_template(id, scope, purpose, blueprint_json, origin_run_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (tid, scope, purpose, blueprint_json, origin_run_id),
        )
        for tag in tags:
            self.con.execute(
                "INSERT OR IGNORE INTO team_template_tag(template_id, tag) VALUES (?, ?)",
                (tid, tag),
            )
        return tid

    def record_eval(self, template_id: str, *, run_id: str | None = None,
                    quality_score: float = 0.0, cost_tokens: int = 0,
                    duration_min: float = 0.0,
                    hard_violations: int = 0, soft_violations: int = 0,
                    notes: str = "") -> None:
        self.con.execute(
            "INSERT INTO team_template_eval(template_id, run_id, quality_score, cost_tokens, "
            "duration_min, hard_violations, soft_violations, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (template_id, run_id, quality_score, cost_tokens, duration_min,
             hard_violations, soft_violations, notes),
        )

    def search(self, *, purpose: str | None, tags: Iterable[str], top_k: int = 3) -> list[dict]:
        """Purpose + 태그 자카드 유사도로 top-K. 단순 PoC."""
        query_tokens = set(t.lower() for t in tags)
        rows = self.con.execute(
            "SELECT id, scope, purpose, blueprint_json FROM team_template "
            "WHERE (? IS NULL OR purpose = ?)",
            (purpose, purpose),
        ).fetchall()
        scored: list[tuple[float, dict]] = []
        for r in rows:
            tag_rows = self.con.execute(
                "SELECT tag FROM team_template_tag WHERE template_id=?", (r["id"],)
            ).fetchall()
            tt = set(t["tag"].lower() for t in tag_rows)
            jaccard = (len(tt & query_tokens) / len(tt | query_tokens)) if (tt | query_tokens) else 0.0
            # 동일 hash 매칭 보너스 — 같은 blueprint 재사용 방지용
            scored.append((jaccard, dict(r)))
        scored.sort(key=lambda x: -x[0])
        return [{"score": s, **row} for s, row in scored[:top_k]]
