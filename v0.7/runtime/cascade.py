"""Auto-cascade re-execution (§10.6 / D-002).

WD가 재발행되어 hash가 바뀌면 downstream을 재실행한다.
가드: max_cascade_depth, cross_team confirm, debounce.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from runtime.lineage import LineageStore


@dataclass
class CascadePolicy:
    mode: str = "auto-cascade"        # auto-cascade | manual | freeze
    max_cascade_depth: int = 5
    cross_team: str = "confirm"       # confirm | auto | block
    debounce_threshold: int = 3
    cost_cap_tokens: int = 100_000
    cost_cap_minutes: int = 30


@dataclass
class CascadeEvent:
    triggered_by_wd_uid: str
    stale_wd_uids: list[str] = field(default_factory=list)
    re_executed_runs: list[str] = field(default_factory=list)
    halted_at_depth: int | None = None
    cross_team_pending_confirm: bool = False


def find_stale_descendants(lineage: LineageStore, wd_uid: str, max_depth: int = 5) -> list[dict]:
    """주어진 WD를 (다른 형태로 재발행되면) consumed한 모든 후속 WD를 추적.
       depth 단위로 BFS, max_depth 도달 시 중단.
    """
    rows = lineage.con.execute(
        """
        WITH RECURSIVE downstream(wd_uid, depth) AS (
          SELECT ?, 0
          UNION ALL
          SELECT ep.wd_uid, d.depth + 1
          FROM downstream d
          JOIN edge_consumed ec ON ec.wd_uid = d.wd_uid
          JOIN edge_produced ep ON ep.run_id = ec.run_id
          WHERE d.depth + 1 <= ?
        )
        SELECT DISTINCT wd_uid, depth FROM downstream WHERE depth > 0 ORDER BY depth
        """,
        (wd_uid, max_depth),
    ).fetchall()
    return [dict(r) for r in rows]


def auto_cascade(lineage: LineageStore, trigger_wd_uid: str,
                 policy: CascadePolicy) -> CascadeEvent:
    """policy.mode=='auto-cascade'에서 stale descendants를 식별하고 가드를 적용.

       PoC: 실제 재실행 트리거는 호출자가 처리. 본 함수는 stale 목록과 cross-team 경계 확인만 반환.
    """
    ev = CascadeEvent(triggered_by_wd_uid=trigger_wd_uid)

    if policy.mode == "freeze":
        # 마킹만 하고 종료
        ev.stale_wd_uids = [r["wd_uid"] for r in find_stale_descendants(lineage, trigger_wd_uid, policy.max_cascade_depth)]
        ev.halted_at_depth = 0
        return ev

    descendants = find_stale_descendants(lineage, trigger_wd_uid, policy.max_cascade_depth)
    ev.stale_wd_uids = [r["wd_uid"] for r in descendants]

    if not descendants:
        return ev

    # 팀 경계 검사
    trigger_team = lineage.con.execute(
        "SELECT team_id FROM work_document WHERE wd_uid=?", (trigger_wd_uid,)
    ).fetchone()
    trigger_team_id = trigger_team["team_id"] if trigger_team else None
    cross_team_descendants = []
    for d in descendants:
        row = lineage.con.execute(
            "SELECT team_id FROM work_document WHERE wd_uid=?", (d["wd_uid"],)
        ).fetchone()
        if row and row["team_id"] != trigger_team_id:
            cross_team_descendants.append(d)

    if cross_team_descendants and policy.cross_team == "confirm":
        ev.cross_team_pending_confirm = True
    # 사용자 confirm 후에 실제 재실행 트리거는 caller의 책임.
    return ev
