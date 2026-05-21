"""LangGraph adapter (v0.3 PoC).

PoC 메모: 실제 LangGraph 라이브러리는 v0.4에서 도입.
v0.3은 *그래프 의미*를 모사하는 가벼운 구현 — Role을 node로 보고 topology 순서대로 호출.
이는 adapter_spec §1의 책임 분담을 정확히 검증하기 위함이다 (LangGraph API의 세부보다
"role=노드 + topology=엣지" 의미가 보존되는지가 핵심).
"""
from __future__ import annotations
import json
import yaml

from adapters.base import HarnessAdapter
from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, TaskNode, Role, WDRef


class LangGraphAdapter(HarnessAdapter):
    name = "langgraph"

    def __init__(self, base_rules: list[dict]):
        self.base_rules = base_rules

    def execute_task(self, *, runtime: CommonRuntime, plan: ExecutionPlan,
                     task: TaskNode, role: Role,
                     team_id: str, mission_id: str | None) -> WDPublishResult:
        # 1. begin task run
        handle = runtime.begin_task_run(task.id, team_id, role.id, mission_id)

        # 2. consult rules
        compiled = runtime.consult_rules(role, plan.blueprint.purpose.id, self.base_rules)
        prompt_snippets = compiled["prompt_snippets"]
        eval_checks = compiled["eval_checks"]

        # 3. build system prompt (6~8개 표준 변수 슬롯)
        purpose_boundary = plan.blueprint.purpose.boundary_statement
        rules_block = "\n".join(prompt_snippets)
        sys_prompt = role.system_prompt_template.format(
            purpose_boundary=purpose_boundary,
            rules_block=rules_block,
            role_responsibility=role.responsibility,
            tools_summary=", ".join(t.name for t in role.tools) or "(없음)",
            output_schema_summary=f"purpose={plan.blueprint.purpose.id} 표준 섹션",
            handoff_context=", ".join(f"{r.doc_id}@v{r.version}" for r in task.inputs) or "(없음)",
        )

        # 4. user prompt
        user_prompt = f"Task: {task.description}\nProduce a Work Document for purpose={plan.blueprint.purpose.id}."

        # 5. LLM call (mock)
        llm_res = runtime.llm_call(handle, role.id, sys_prompt, user_prompt, tools=role.tools)

        # 6. publish WD — role별 fixture 사용 (mock 응답을 frontmatter/body로 변환)
        try:
            payload = json.loads(llm_res.text)
        except Exception:
            payload = {"raw": llm_res.text}
        fm = payload.get("frontmatter", {})
        body = payload.get("body_md", f"# {task.description}\n\n> mock body for {role.id}\n")

        rules_applied = [r["id"] for r in self.base_rules]
        res = runtime.publish_wd(
            handle,
            doc_id=task.output_doc_id,
            purpose=plan.blueprint.purpose.id,
            frontmatter=fm,
            body_md=body,
            role_id=role.id,
            rules_applied=rules_applied,
            consumes=task.inputs,
        )

        # 7. end run
        runtime.end_task_run(handle, status="success" if res.status == "final" else "failed",
                             error=None if res.status == "final" else "schema/body validation failed")
        return res
