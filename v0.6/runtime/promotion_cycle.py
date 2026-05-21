"""Extra WD → 표준 섹션 승격 사이클 (D-009).

30일 / 10팀 임계. PoC: 라이브러리에 누적된 Extra WD `kind`를 집계해
임계 충족 시 *승격 후보*로 사용자에게 제시.
"""
from __future__ import annotations
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass
class PromotionCandidate:
    kind: str
    distinct_teams: int
    occurrences: int
    first_seen: str
    last_seen: str


def scan_extras(lineage_store, *, window_days: int = 30, team_threshold: int = 10) -> list[PromotionCandidate]:
    """work_document.frontmatter_json 안의 extras.items[].kind를 집계."""
    rows = lineage_store.con.execute(
        "SELECT team_id, frontmatter_json, created_at FROM work_document "
        "WHERE created_at >= ? "
        "AND frontmatter_json LIKE '%\"extras\"%'",
        ((datetime.now(timezone.utc) - timedelta(days=window_days)).isoformat(),),
    ).fetchall()

    by_kind_teams: dict[str, set] = {}
    by_kind_occurrences: Counter = Counter()
    by_kind_first: dict[str, str] = {}
    by_kind_last: dict[str, str] = {}
    for r in rows:
        try:
            fm = json.loads(r["frontmatter_json"])
        except Exception:
            continue
        extras = fm.get("extras") or {}
        if not extras.get("enabled"):
            continue
        for it in (extras.get("items") or []):
            k = it.get("kind")
            if not k:
                continue
            by_kind_teams.setdefault(k, set()).add(r["team_id"])
            by_kind_occurrences[k] += 1
            ts = r["created_at"]
            if k not in by_kind_first or ts < by_kind_first[k]:
                by_kind_first[k] = ts
            if k not in by_kind_last or ts > by_kind_last[k]:
                by_kind_last[k] = ts

    candidates = []
    for k, teams in by_kind_teams.items():
        if len(teams) >= team_threshold:
            candidates.append(PromotionCandidate(
                kind=k,
                distinct_teams=len(teams),
                occurrences=by_kind_occurrences[k],
                first_seen=by_kind_first[k],
                last_seen=by_kind_last[k],
            ))
    return candidates
