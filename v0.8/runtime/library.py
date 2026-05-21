"""Template Library v2 (W3) — TF-IDF cosine 기반 의미 검색.

이전 자카드 검색은 태그 일치 위주였음. W3 강화:
  · Blueprint의 자연어 필드(boundary_statement, role responsibilities, capabilities)를
    하나의 문서로 합쳐 TF-IDF 임베딩.
  · 쿼리도 같은 방식으로 임베딩 후 cosine top-K.
  · 태그 자카드는 *보너스 가중치*로 결합.

fallback: scikit-learn 없으면 기존 자카드.
"""
from __future__ import annotations
import json
import hashlib
import re
from typing import Iterable, Optional

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    _HAS_SK = True
except ImportError:
    _HAS_SK = False


def _blueprint_text(bp: dict) -> str:
    parts = []
    purpose = bp.get("purpose") or {}
    parts.append(purpose.get("boundary_statement", ""))
    for r in bp.get("roles", []):
        parts.append(r.get("name", ""))
        parts.append(r.get("responsibility", ""))
        parts.extend(r.get("capabilities", []))
    return "\n".join(p for p in parts if p)


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


class TemplateLibrary:
    def __init__(self, lineage):
        self.lin = lineage
        self.con = lineage.con
        self._vec_cache = None
        self._index_dirty = True

    def register(self, *, scope: str, purpose, blueprint_json: str,
                 origin_run_id=None, tags=()):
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
        self._index_dirty = True
        return tid

    def record_eval(self, template_id, *, run_id=None, quality_score=0.0,
                    cost_tokens=0, duration_min=0.0,
                    hard_violations=0, soft_violations=0, notes=""):
        self.con.execute(
            "INSERT INTO team_template_eval(template_id, run_id, quality_score, cost_tokens, "
            "duration_min, hard_violations, soft_violations, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (template_id, run_id, quality_score, cost_tokens, duration_min,
             hard_violations, soft_violations, notes),
        )

    def _rebuild_index(self):
        rows = self.con.execute(
            "SELECT id, scope, purpose, blueprint_json FROM team_template"
        ).fetchall()
        self._rows = [dict(r) for r in rows]
        self._docs = [_blueprint_text(json.loads(r["blueprint_json"])) for r in self._rows]
        if _HAS_SK and self._docs:
            self._vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_df=0.95)
            self._matrix = self._vec.fit_transform(self._docs)
        else:
            self._vec = None
            self._matrix = None
        self._index_dirty = False

    def search(self, *, purpose: Optional[str], query_text: Optional[str] = None,
               tags: Iterable[str] = (), top_k: int = 3) -> list[dict]:
        if self._index_dirty:
            self._rebuild_index()
        if not self._rows:
            return []
        # purpose filter
        candidate_idx = [i for i, r in enumerate(self._rows)
                         if (purpose is None or r["purpose"] == purpose)]
        if not candidate_idx:
            return []
        tag_set = set(t.lower() for t in tags)

        if _HAS_SK and self._vec is not None and query_text:
            qv = self._vec.transform([query_text])
            sims = cosine_similarity(qv, self._matrix[candidate_idx]).flatten()
            scored = []
            for ci, sim in zip(candidate_idx, sims):
                row = self._rows[ci]
                row_tags = set(t["tag"].lower() for t in self.con.execute(
                    "SELECT tag FROM team_template_tag WHERE template_id=?",
                    (row["id"],)
                ).fetchall())
                jac = _jaccard(row_tags, tag_set)
                # 가중 결합: TF-IDF cosine 0.7 + 태그 자카드 0.3
                score = 0.7 * float(sim) + 0.3 * jac
                scored.append((score, {"id": row["id"], "scope": row["scope"],
                                       "purpose": row["purpose"],
                                       "cosine": float(sim), "jaccard": jac}))
        else:
            # fallback: 태그 자카드만
            scored = []
            for ci in candidate_idx:
                row = self._rows[ci]
                row_tags = set(t["tag"].lower() for t in self.con.execute(
                    "SELECT tag FROM team_template_tag WHERE template_id=?",
                    (row["id"],)
                ).fetchall())
                jac = _jaccard(row_tags, tag_set)
                scored.append((jac, {"id": row["id"], "scope": row["scope"],
                                     "purpose": row["purpose"],
                                     "cosine": 0.0, "jaccard": jac}))

        scored.sort(key=lambda x: -x[0])
        return [{"score": s, **info} for s, info in scored[:top_k]]
