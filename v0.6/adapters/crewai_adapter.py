"""CrewAI adapter (v0.4 PoC).

LangGraphAdapter와 같은 IR을 받아 *다른 셈맨틱*으로 처리한다는 시그니처는 동일.
v0.4 PoC에서는 실제 CrewAI 라이브러리 호출 없이 *역할 = Agent, task = Task* 매핑만 모사
하면서, 같은 IR이면 같은 hash가 나오는지를 검증한다 (IR 중립성).
"""
from __future__ import annotations
import json

from adapters.base import HarnessAdapter
from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, TaskNode, Role, WDRef


class CrewAIAdapter(HarnessAdapter):
    name = "crewai"

    def __init__(self, base_rules: list[dict]):
        self.base_rules = base_rules

    def execute_task(self, *, runtime: CommonRuntime, plan: ExecutionPlan,
                     task: TaskNode, role: Role,
                     team_id: str, mission_id: str | None) -> WDPublishResult:
        # 어댑터의 셈맨틱 차이: CrewAI는 Agent.backstory에 룰을 박는 방식.
        # 그러나 publish_wd에 들어가는 frontmatter/body는 *IR과 fixture로부터만* 만들어지므로
        # 동일 IR + 동일 fixture는 동일 hash를 만든다.
        handle = runtime.begin_task_run(task.id, team_id, role.id, mission_id)
        compiled = runtime.consult_rules(role, plan.blueprint.purpose.id, self.base_rules)

        # CrewAI에서는 backstory에 시스템 룰을 합치는 게 자연스럽다.
        backstory = (
            f"{role.responsibility}\n\n"
            f"[팀 경계] {plan.blueprint.purpose.boundary_statement}\n\n"
            "[시스템 룰]\n" + "\n".join(compiled["prompt_snippets"])
        )
        # 위 backstory는 LLM 호출 입력으로만 들어가며 hash 계산에는 포함되지 않음.
        user_prompt = (
            f"Task: {task.description}\n"
            f"Inputs: {[r.doc_id+'@v'+str(r.version) for r in task.inputs]}\n"
        )
        llm_res = runtime.llm_call(handle, role.id, backstory, user_prompt, tools=role.tools)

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
        runtime.end_task_run(handle,
                             status="success" if res.status == "final" else "failed")
        return res
