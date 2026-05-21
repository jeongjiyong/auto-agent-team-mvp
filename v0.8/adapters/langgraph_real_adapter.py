"""실 LangGraph 어댑터 (v0.8 W2).

이전 langgraph_adapter.py는 *셈맨틱 모사*. 본 어댑터는 *실 LangGraph 라이브러리*를 사용한다.
- Role -> Node (함수)
- Topology edges -> StateGraph.add_edge
- entry -> set_entry_point
- LLM 호출은 W1의 CommonRuntime.llm_call() 경유 (provider 추상 유지)
- publish_wd 는 공통 런타임 책임 (어댑터 spec 준수)
"""
from __future__ import annotations
import json
from typing import TypedDict, Any

from langgraph.graph import StateGraph, END

from adapters.base import HarnessAdapter
from runtime.common import CommonRuntime, WDPublishResult
from runtime.types import ExecutionPlan, TaskNode, Role, WDRef


class _TeamState(TypedDict, total=False):
    """LangGraph state — 각 node가 임시 산출과 발행된 WD ref를 누적."""
    last_publish: dict
    outputs: dict   # role_id -> publish result dict
    inputs: list    # WDRef list


class LangGraphRealAdapter(HarnessAdapter):
    name = "langgraph_real"

    def __init__(self, base_rules: list[dict]):
        self.base_rules = base_rules

    def execute_task(self, *, runtime: CommonRuntime, plan: ExecutionPlan,
                     task: TaskNode, role: Role,
                     team_id: str, mission_id):
        """단일 task 단위 실행 (어댑터 spec과 호환).
        본 어댑터는 *실 StateGraph 객체*를 만들고, 그 그래프를 invoke한다.
        """
        # 1. node 함수 구성
        def role_node(state):
            handle = runtime.begin_task_run(task.id, team_id, role.id, mission_id)
            compiled = runtime.consult_rules(role, plan.blueprint.purpose.id, self.base_rules)
            sys_prompt = role.system_prompt_template.format(
                purpose_boundary=plan.blueprint.purpose.boundary_statement,
                rules_block="\n".join(compiled["prompt_snippets"]),
                role_responsibility=role.responsibility,
                tools_summary=", ".join(t.name for t in role.tools) or "(none)",
                output_schema_summary=f"purpose={plan.blueprint.purpose.id} standard sections",
                handoff_context=", ".join(f"{r.doc_id}@v{r.version}" for r in task.inputs) or "(none)",
            )
            user_prompt = f"Task: {task.description}\nProduce a WD for purpose={plan.blueprint.purpose.id}."
            llm_res = runtime.llm_call(handle, role.id, sys_prompt, user_prompt, tools=role.tools)
            try:
                payload = json.loads(llm_res.text)
            except Exception:
                payload = {"raw": llm_res.text}
            fm = payload.get("frontmatter", {})
            body = payload.get("body_md", f"# {task.description}\n\n> mock body\n")
            res = runtime.publish_wd(
                handle,
                doc_id=task.output_doc_id,
                purpose=plan.blueprint.purpose.id,
                frontmatter=fm, body_md=body,
                role_id=role.id,
                rules_applied=[r["id"] for r in self.base_rules],
                consumes=task.inputs,
            )
            runtime.end_task_run(handle, status="success" if res.status == "final" else "failed")
            return {"last_publish": {"doc_id": res.doc_id, "version": res.version,
                                     "hash": res.hash, "status": res.status, "wd_uid": res.wd_uid}}

        # 2. *실* StateGraph 생성
        sg = StateGraph(_TeamState)
        sg.add_node(role.id, role_node)
        sg.set_entry_point(role.id)
        sg.add_edge(role.id, END)
        compiled_graph = sg.compile()

        # 3. invoke
        final_state = compiled_graph.invoke({"inputs": [], "outputs": {}})
        pub = final_state["last_publish"]
        return WDPublishResult(
            wd_uid=pub["wd_uid"], doc_id=pub["doc_id"], version=pub["version"],
            status=pub["status"], hash=pub["hash"],
        )
