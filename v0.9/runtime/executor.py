"""Single-wave Executor (v0.3 PoC). 병렬 wave 디스패처는 v0.4."""
from __future__ import annotations
from dataclasses import dataclass

from .common import CommonRuntime, WDPublishResult
from .types import ExecutionPlan, WDRef


@dataclass
class ExecutionResult:
    mission_id: str | None
    team_id: str
    wds: list[WDPublishResult]
    success: bool
    error: str | None = None


class SingleWaveExecutor:
    """Wave별 순차 실행. 같은 wave 안에서도 v0.3은 순차(병렬 X, v0.4 도입)."""

    def __init__(self, runtime: CommonRuntime, adapter):
        self.runtime = runtime
        self.adapter = adapter      # HarnessAdapter (LangGraph/CrewAI)

    def run(self, plan: ExecutionPlan, mission_id: str | None = None) -> ExecutionResult:
        team_id = plan.blueprint.purpose.id  # 단일 team = purpose id (단순화)
        wds: list[WDPublishResult] = []
        try:
            for wave in plan.waves:
                for tid in wave:
                    task = plan.task_by_id(tid)
                    role = next(r for r in plan.blueprint.roles if r.id == task.role_id)
                    # 어댑터에 위임
                    res = self.adapter.execute_task(
                        runtime=self.runtime,
                        plan=plan,
                        task=task,
                        role=role,
                        team_id=team_id,
                        mission_id=mission_id,
                    )
                    wds.append(res)
            return ExecutionResult(mission_id=mission_id, team_id=team_id, wds=wds, success=True)
        except Exception as e:
            return ExecutionResult(mission_id=mission_id, team_id=team_id, wds=wds, success=False, error=str(e))
