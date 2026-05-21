"""Mission — multi-team orchestration (§8.5)."""
from __future__ import annotations
from dataclasses import dataclass, field

from runtime.types import TeamBlueprint, ExecutionPlan, WDRef


@dataclass
class TeamPlan:
    team_id: str                  # 보통 purpose.id
    blueprint: TeamBlueprint
    plan: ExecutionPlan


@dataclass
class HandoffEdge:
    from_team: str
    to_team: str
    artifact_doc_id: str          # WD doc_id
    required_status: str = "final"


@dataclass
class Mission:
    id: str
    project_ref: str
    teams: list[TeamPlan]
    flow: list[HandoffEdge] = field(default_factory=list)

    def topological_team_order(self) -> list[str]:
        # 단순 위상정렬 (PoC)
        deps = {t.team_id: set() for t in self.teams}
        for e in self.flow:
            deps[e.to_team].add(e.from_team)
        order: list[str] = []
        remaining = set(deps)
        while remaining:
            ready = [tid for tid in remaining if not (deps[tid] & remaining)]
            if not ready:
                raise RuntimeError("Mission flow has a cycle")
            ready.sort()
            for r in ready:
                order.append(r)
                remaining.discard(r)
        return order
