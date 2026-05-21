"""Abstract HarnessAdapter (v0.3)."""
from __future__ import annotations
from abc import ABC, abstractmethod

from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, TaskNode, Role


class HarnessAdapter(ABC):
    name: str = "abstract"

    @abstractmethod
    def execute_task(self, *, runtime: CommonRuntime, plan: ExecutionPlan,
                     task: TaskNode, role: Role,
                     team_id: str, mission_id: str | None) -> WDPublishResult: ...
