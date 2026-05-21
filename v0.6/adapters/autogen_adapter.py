"""AutoGen adapter (v0.6 stress test).

AutoGen은 *대화 기반* — conversation-as-DAG 패러다임이 LangGraph/CrewAI와 결이 다르다.
이 어댑터의 통과는 IR 중립성의 *결정적 증명*: 같은 IR이 다른 추상에서도 같은 hash를 낸다.

PoC 메모: 실제 AutoGen 라이브러리 없이 의미만 모사. 핵심은
publish_wd()가 IR과 fixture만 사용하므로 어댑터 추상이 어떻든 hash가 같다는 것.
"""
from __future__ import annotations
import json

from adapters.base import HarnessAdapter
from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, TaskNode, Role, WDRef


class AutoGenAdapter(HarnessAdapter):
    name = "autogen"

    def __init__(self, base_rules: list[dict]):
        self.base_rules = base_rules

    def execute_task(self, *, runtime: CommonRuntime, plan: ExecutionPlan,
                     task: TaskNode, role: Role,
                     team_id: str, mission_id: str | None) -> WDPublishResult:
        # AutoGen 셈맨틱: 각 Role = ConversationAgent. user_proxy + assistant 패턴.
        # PoC에서는 "대화 한 턴" 형태로 LLM 호출.
        handle = runtime.begin_task_run(task.id, team_id, role.id, mission_id)
        compiled = runtime.consult_rules(role, plan.blueprint.purpose.id, self.base_rules)

        # AutoGen은 system_message 인자에 룰을 합치는 게 자연스럽다.
        system_message = (
            f"You are {role.id}. {role.responsibility}\n\n"
            f"Purpose boundary: {plan.blueprint.purpose.boundary_statement}\n\n"
            "Rules:\n" + "\n".join(compiled["prompt_snippets"])
        )
        # AutoGen은 user_proxy가 task를 던지는 식
        user_message = (
            f"As a conversation agent, complete: {task.description}\n"
            f"Inputs: {[r.doc_id+'@v'+str(r.version) for r in task.inputs]}\n"
        )
        llm_res = runtime.llm_call(handle, role.id, system_message, user_message, tools=role.tools)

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
