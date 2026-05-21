"""Parallel-wave Executor (v0.4).

같은 wave 안의 task는 thread pool로 병렬. wave 사이엔 직렬 (의존성).
ToS와 LLM 호출이 IO-bound라는 가정 — ThreadPoolExecutor 충분.
SQLite는 같은 connection이 다중 스레드에 안전치 않으므로 *큰 잠금*으로 직렬화.
"""
from __future__ import annotations
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, WDRef


@dataclass
class ParallelExecutionResult:
    mission_id: str | None
    wds: list[WDPublishResult]
    success: bool
    error: str | None = None


class ParallelWaveExecutor:
    def __init__(self, runtime: CommonRuntime, adapter, max_workers: int = 4):
        self.runtime = runtime
        self.adapter = adapter
        self.max_workers = max_workers
        self.lock = threading.Lock()

    def run(self, plan: ExecutionPlan, mission_id: str | None = None) -> ParallelExecutionResult:
        team_id = plan.blueprint.purpose.id
        all_wds: list[WDPublishResult] = []
        try:
            for wave_i, wave in enumerate(plan.waves):
                if len(wave) == 1:
                    # 단일 task — 순차
                    tid = wave[0]
                    task = plan.task_by_id(tid)
                    role = next(r for r in plan.blueprint.roles if r.id == task.role_id)
                    with self.lock:
                        res = self.adapter.execute_task(
                            runtime=self.runtime, plan=plan, task=task, role=role,
                            team_id=team_id, mission_id=mission_id)
                    all_wds.append(res)
                else:
                    # 병렬 wave
                    with ThreadPoolExecutor(max_workers=min(self.max_workers, len(wave))) as pool:
                        futures = []
                        for tid in wave:
                            task = plan.task_by_id(tid)
                            role = next(r for r in plan.blueprint.roles if r.id == task.role_id)
                            futures.append(pool.submit(self._run_one, plan, task, role, team_id, mission_id))
                        for fut in as_completed(futures):
                            all_wds.append(fut.result())
            return ParallelExecutionResult(mission_id=mission_id, wds=all_wds, success=True)
        except Exception as e:
            return ParallelExecutionResult(mission_id=mission_id, wds=all_wds, success=False, error=str(e))

    def _run_one(self, plan, task, role, team_id, mission_id):
        with self.lock:        # SQLite 안전성 위해 publish 전체를 잠금 (실 LLM 호출은 잠금 밖이 이상적, v0.5 개선)
            return self.adapter.execute_task(
                runtime=self.runtime, plan=plan, task=task, role=role,
                team_id=team_id, mission_id=mission_id)
