"""Core IR types (v0.3 PoC, simplified from v0.1.5 §6 spec)."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal, Any

Purpose = Literal[
    "research", "analysis", "planning", "design", "development", "testing", "delivery", "custom"
]
WDStatus = Literal["draft", "final", "superseded", "failed"]
TaskRunStatus = Literal["running", "success", "failed", "cancelled"]


@dataclass
class WDRef:
    doc_id: str
    version: int


@dataclass
class ToolBinding:
    name: str
    source: Literal["skill", "mcp_connector", "builtin"]
    source_ref: str
    required: bool = False
    constraints: dict = field(default_factory=dict)
    capability_id: str = ""


@dataclass
class Role:
    id: str
    name: str
    responsibility: str
    capabilities: list[str]
    system_prompt_template: str
    tools: list[ToolBinding] = field(default_factory=list)
    memory_policy: dict = field(default_factory=lambda: {"scope": "private", "retention": "per_run"})


@dataclass
class Topology:
    kind: Literal["hierarchical", "flat", "dag", "debate"]
    edges: list[dict] = field(default_factory=list)
    leader: str | None = None


@dataclass
class PurposeBlock:
    id: Purpose
    boundary_statement: str
    out_of_scope: list[str] = field(default_factory=list)


@dataclass
class TeamBlueprint:
    version: str
    project_ref: str
    purpose: PurposeBlock
    topology: Topology
    roles: list[Role]
    rules: dict = field(default_factory=dict)        # base_ref, team_rules, role_rules, merged
    shared: dict = field(default_factory=dict)
    termination: dict = field(default_factory=lambda: {"kind": "max_turns", "params": {"max_turns": 6}})


@dataclass
class TaskNode:
    id: str
    description: str
    role_id: str
    inputs: list[WDRef] = field(default_factory=list)
    output_doc_id: str = ""
    depends_on: list[str] = field(default_factory=list)


@dataclass
class ExecutionPlan:
    blueprint: TeamBlueprint
    tasks: list[TaskNode]
    waves: list[list[str]]                           # task_id 그룹

    def task_by_id(self, tid: str) -> TaskNode:
        for t in self.tasks:
            if t.id == tid:
                return t
        raise KeyError(tid)
