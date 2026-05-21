"""CommonRuntime — 어댑터에게 제공되는 통합 서비스."""
from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Any, Callable

from .canonical import canonical_frontmatter, canonical_body, compute_hash, assemble_wd_md
from .lineage import LineageStore
from .validation import WDValidator
from .mock_llm import MockLLM, LLMResult
from .types import WDRef, ToolBinding, Role


@dataclass
class TaskRunHandle:
    run_id: str
    task_id: str
    team_id: str
    instance_id: str
    mission_id: str | None
    tokens: int = 0
    tool_calls_n: int = 0


@dataclass
class WDPublishResult:
    wd_uid: str
    doc_id: str
    version: int
    status: str
    hash: str


class CommonRuntime:
    """공통 런타임. WD 발행·Lineage 기록·LLM 호출·룰 컴파일을 통합 제공."""

    def __init__(self, db_path: str = ":memory:",
                 llm_factory: Callable[[str], Any] | None = None,
                 role_responses: dict | None = None):
        self.lineage = LineageStore(db_path)
        self.validator = WDValidator()
        self._llm_factory = llm_factory or (lambda role_id: MockLLM(role_id, role_responses or {}))

    # ─── TaskRun lifecycle ───────────────────────────────────────────
    def begin_task_run(self, task_id: str, team_id: str, role_id: str,
                       mission_id: str | None = None) -> TaskRunHandle:
        instance_id = self.lineage.spawn_agent_instance(role_id, team_id, mission_id)
        run_id = self.lineage.begin_task_run(task_id, team_id, instance_id, mission_id)
        return TaskRunHandle(run_id=run_id, task_id=task_id, team_id=team_id,
                             instance_id=instance_id, mission_id=mission_id)

    def end_task_run(self, handle: TaskRunHandle, status: str = "success",
                     error: str | None = None) -> None:
        self.lineage.end_task_run(handle.run_id, status=status, error=error,
                                  tokens_used=handle.tokens, tool_calls=handle.tool_calls_n)

    # ─── LLM ─────────────────────────────────────────────────────────
    def llm_call(self, handle: TaskRunHandle, role_id: str,
                 system_prompt: str, user_prompt: str,
                 tools: list[ToolBinding] | None = None,
                 output_schema: dict | None = None) -> LLMResult:
        llm = self._llm_factory(role_id)
        res = llm.call(system_prompt, user_prompt, tools or [], output_schema)
        handle.tokens += res.tokens_in + res.tokens_out
        handle.tool_calls_n += len(res.tool_calls)
        return res

    # ─── Publish WD ──────────────────────────────────────────────────
    def publish_wd(self, handle: TaskRunHandle, *,
                   doc_id: str, purpose: str,
                   frontmatter: dict, body_md: str,
                   role_id: str, rules_applied: list[str],
                   consumes: list[WDRef] = ()) -> WDPublishResult:
        # 1. assemble producer + structural fields
        fm = dict(frontmatter)
        fm.setdefault("producer", {
            "team_id": handle.team_id,
            "role_id": role_id,
            "task_id": handle.task_id,
        })
        if handle.mission_id:
            fm["producer"]["mission_id"] = handle.mission_id
        if consumes:
            fm["inputs"] = [{"doc_id": r.doc_id, "version": r.version} for r in consumes]
        fm["purpose"] = purpose
        fm["doc_id"] = doc_id
        fm["status"] = fm.get("status", "final")
        fm["rules_applied"] = rules_applied
        fm["schema_ref"] = "wd_v1_md.schema.json"

        # 2. version 결정 (재실행 시 +1, 이전 final → superseded)
        prev_max = self.lineage.find_max_version(doc_id)
        version = prev_max + 1
        fm["version"] = version
        if "created_at" not in fm:
            fm["created_at"] = "2026-05-21T00:00:00Z"
        fm["updated_at"] = "2026-05-21T00:00:00Z"

        # 3. canonical + hash
        c_fm = canonical_frontmatter({k: v for k, v in fm.items() if k != "hash"})
        c_body = canonical_body(body_md)
        h = compute_hash(c_fm, c_body)
        fm["hash"] = h

        # 4. 검증 (스키마 + body)
        errs = self.validator.validate(fm, body_md)
        status = "failed" if errs else "final"

        # 5. superseded 처리
        if status == "final" and prev_max > 0:
            self.lineage.supersede_previous(doc_id)

        # 6. insert + edges
        wd_uid = self.lineage.insert_wd(
            doc_id=doc_id, version=version, status=status, purpose=purpose,
            team_id=handle.team_id, role_id=role_id, task_id=handle.task_id,
            run_id=handle.run_id, frontmatter_json=json.dumps(fm, ensure_ascii=False),
            body_md=body_md, hash_value=h, rules_applied=rules_applied,
            schema_ref="wd_v1_md.schema.json",
        )
        # 7. consumed edges
        for r in consumes:
            consumed_wd = self.lineage.get_wd_by_ref(r.doc_id, r.version)
            if consumed_wd:
                self.lineage.record_consumed(handle.run_id, consumed_wd["wd_uid"])

        return WDPublishResult(wd_uid=wd_uid, doc_id=doc_id, version=version,
                               status=status, hash=h)

    # ─── Rule consultation ───────────────────────────────────────────
    def consult_rules(self, role: Role, purpose: str, base_rules: list[dict]) -> dict:
        """base_rules.yaml의 룰 목록을 받아 prompt_snippets + tool_constraints + eval_checks 반환."""
        snippets: list[str] = []
        constraints: dict = {}
        eval_checks: list[dict] = []
        for rule in base_rules:
            ct = rule.get("compiles_to") or {}
            if ct.get("prompt_snippet"):
                snippets.append(f"[{rule['id']}] {ct['prompt_snippet'].strip()}")
            if ct.get("tool_constraints"):
                # naive merge (deeper merge는 v0.4)
                for k, v in ct["tool_constraints"].items():
                    constraints[k] = v
            if ct.get("eval_check"):
                eval_checks.append({"rule_id": rule["id"], **ct["eval_check"]})
        return {
            "prompt_snippets": snippets,
            "tool_constraints": constraints,
            "eval_checks": eval_checks,
        }

    def close(self):
        self.lineage.close()
