# 어댑터 인터페이스 명세 (D8 / v0.2)

> **목적**: TeamBlueprint(IR) → 어댑터 산출물의 *함수 시그니처와 변환 규칙*을 확정. LangGraph·CrewAI 어댑터 구현자가 추가 질문 없이 코드를 짤 수 있는 수준의 계약.
>
> **선행**: D1~D7 모두 통과.
> **출력 형태**: 본 문서 + (v0.3 PoC에서 실제 어댑터 코드)

---

## 1. 책임 분담 (어댑터 vs 공통 런타임)

각 일을 누가 하는지 확정. 이 분리가 무너지면 두 어댑터의 셈맨틱이 어긋난다.

| 일 | 어댑터(LangGraph / CrewAI) | 공통 런타임 |
|---|:---:|:---:|
| Blueprint → 실행 가능 객체 변환 | ✅ | – |
| LLM 호출 (prompt 조립·실행) | ✅ | – |
| 도구 바인딩 적용 (allowlist 검증) | ✅ | – |
| TaskRun 생성·종료 기록 | – | ✅ |
| WD 발행 (frontmatter 합성 + body assemble + canonical + hash) | – | ✅ |
| Lineage 엣지 기록 (PERFORMED_BY / PRODUCED / CONSUMED) | – | ✅ |
| 스키마 검증 (frontmatter ajv + body H2) | – | ✅ |
| Rule 컴파일 (룰 → prompt/tool/eval) | – | ✅ (어댑터가 사용) |
| Judge 디스패치 | – | ✅ |
| 재실행/cascade | – | ✅ |
| Run Report 생성 | – | ✅ |

> **원칙**: 어댑터는 *LLM 호출과 그래프 구조*만 다룬다. 그 외 모든 시스템적 책임은 공통 런타임이 담당. 이 분리로 새 어댑터가 들어와도 시스템 의미는 변하지 않는다.

---

## 2. 공통 함수 시그니처 (어댑터 → 런타임 → 어댑터)

```python
# runtime/adapter_api.py — 모든 어댑터가 구현해야 할 추상

class HarnessAdapter(Protocol):

    name: str                           # "langgraph" / "crewai"

    def compile(
        self,
        blueprint: TeamBlueprint,       # 또는 Mission
        rule_set: RuleSet,              # 머지·검증 완료된 룰
        capability_skill_map: SkillMap, # ToolBinding 후보
        runtime: CommonRuntime          # 발행·trace·DB 접근
    ) -> CompiledTeam:
        """
        Blueprint를 실행 가능한 객체로 변환. 실행은 별도(execute) 호출.
        반환된 CompiledTeam은 *재실행 가능*해야 한다 (입력 동일 → 출력 동일, 단 LLM 비결정성 제외).
        """

    def execute(
        self,
        compiled: CompiledTeam,
        plan: ExecutionPlan,            # wave 단위 task DAG
        context: ExecutionContext       # mission_id, run policies
    ) -> ExecutionResult:
        """
        Execution Plan에 따라 wave별로 task를 디스패치. 각 task의 출력 WD는 runtime.publish_wd()로 발행.
        """
```

**CommonRuntime이 어댑터에게 제공하는 서비스**:

```python
class CommonRuntime(Protocol):

    def begin_task_run(self, task_id: str, team_id: str, instance: AgentInstance) -> TaskRunHandle:
        """TaskRun 생성, PERFORMED_BY 엣지 즉시 기록. tokens/tool_calls 카운터 시작."""

    def end_task_run(self, handle: TaskRunHandle, status: Literal["success","failed","cancelled"], error: str | None = None) -> None:
        """TaskRun 종료, ended_at 기록."""

    def publish_wd(
        self,
        handle: TaskRunHandle,
        doc_id: str,
        purpose: Purpose,
        frontmatter: dict,              # 구조화 메타 + 복합 데이터
        body_md: str,                   # H1+blockquote+표준 H2
        rules_applied: list[str],
        consumes: list[WDRef] = (),     # CONSUMED 엣지 자동 기록
    ) -> WDHandle:
        """
        절차:
          1. canonical_form() 적용
          2. SHA-256 → hash
          3. version 결정 (기존 doc_id 있으면 max+1, 이전 final은 superseded)
          4. wd_v1_md.schema.json 검증 → 실패면 WD.status=failed
          5. body H2 검증 (wd_v1_md_body_sections.yaml) → 실패면 status=failed
          6. work_document insert + edge_produced 자동 기록
          7. consumes 목록으로 edge_consumed 자동 기록
        반환: 발행된 WD의 (wd_uid, doc_id, version, status, hash)
        """

    def llm_call(
        self,
        handle: TaskRunHandle,
        system_prompt: str,
        user_prompt: str,
        tools: list[ToolBinding],
        output_schema: dict | None = None
    ) -> LLMResult:
        """
        모든 LLM 호출의 단일 진입점. 어댑터는 이것만 호출하면 토큰·툴콜·trace가 자동 기록된다.
        결정적 실행을 위해 v0.3 PoC는 mock_llm을 통과시킬 수 있다.
        """

    def consult_rules(self, role: Role, purpose: Purpose) -> CompiledRules:
        """
        Role × Purpose에 적용될 룰을 머지·컴파일해서 다음을 반환:
          - prompt_snippets: [str]      # system_prompt에 append
          - tool_constraints: dict       # allow/deny 등
          - eval_checks: [EvalCheck]     # publish 후 Judge가 평가
        """

    def get_skill_bindings(self, capability_ids: list[str]) -> list[ToolBinding]:
        """capability_skill_map.yaml + MCP connector 후보를 합쳐 ToolBinding 후보 반환."""
```

---

## 3. ToolBinding 추상 (Skill + MCP Connector 통합)

Wave 2 부수 발견을 반영해 ToolBinding은 두 출처를 동등하게 받는다.

```python
@dataclass
class ToolBinding:
    name: str                          # 호출명. 예: "web_search", "linear_issue_create"
    source: Literal["skill", "mcp_connector", "builtin"]
    source_ref: str                    # skill명 또는 MCP server.tool 식별
    required: bool                     # Role의 작동에 필수인가
    constraints: dict                  # rate_limit, allowlist 추가 등 (룰에서 주입됨)
    capability_id: str                 # 어느 capability에 묶였는가
```

**해소 순서** (CommonRuntime.get_skill_bindings):
1. capability_skill_map에 매핑된 Skill 후보 → ToolBinding(source="skill")
2. MCP connector 카탈로그에서 capability 친화 도구 검색 → ToolBinding(source="mcp_connector")
3. 표준 builtin(예: web_fetch) → ToolBinding(source="builtin")
4. base.tool_allowlist 룰이 *허용 목록*을 좁히면 그 결과만 최종 채택.

> 어댑터는 ToolBinding의 *source*에 따라 호출 경로를 분기한다.
>   - LangGraph: `bind_tools()` 또는 ToolNode
>   - CrewAI: `Agent(tools=[...])`

---

## 4. Publish 절차 — Canonical Form & Hash

`runtime.publish_wd()` 안에서 어댑터가 신경 쓰지 않아도 자동 수행되는 단계.

```python
def canonical_form(frontmatter: dict, body_md: str) -> tuple[str, str]:
    """
    Returns: (canonical_fm_yaml, canonical_body_md)
    """
    # 1. Frontmatter
    fm_sorted = sort_dict_keys_recursive(frontmatter)
    fm_yaml = yaml.dump(fm_sorted, allow_unicode=True, sort_keys=True,
                        default_style='"', default_flow_style=False)
    fm_yaml = strip_trailing_ws_per_line(fm_yaml).rstrip("\n") + "\n"

    # 2. Body
    body = body_md.replace("\r\n", "\n").replace("\r", "\n")
    body = "\n".join(line.rstrip() for line in body.split("\n"))
    body = re.sub(r"\n{3,}", "\n\n", body)
    body = body.strip("\n") + "\n"
    return fm_yaml, body


def compute_hash(canonical_fm: str, canonical_body: str) -> str:
    payload = canonical_fm + "\n---BODY---\n" + canonical_body
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

이로써 *같은 입력은 같은 hash*. 어댑터가 다르더라도 같은 IR을 받으면 같은 hash가 나와야 한다 — IR 중립성 시험의 핵심 지표.

---

## 5. Evaluator의 두 경로

Wave 2 부수 발견 반영. Judge별로 *deterministic / LLM-driven* 경로를 분리.

```python
class EvalRoute(Enum):
    DETERMINISTIC = "deterministic"     # 정규식·정적 검증 (rule_judge 전체, citation_judge 일부)
    LLM_DRIVEN   = "llm_driven"         # LLM 판단 (quality_judge, citation_judge 일부)


# Evaluator는 EvalCheck마다 어느 경로로 처리할지 결정
def dispatch_judge(check: EvalCheck) -> EvalRoute:
    DETERMINISTIC_CHECKS = {
        "pii_scan", "tool_calls_in_allowlist", "output_schema_valid",
        "reviewer_signoff_present", "trace_completeness", "budget_under_cap",
        "citations_present"   # frontmatter.sources 구조 검증만 (URL 도달성은 LLM/도구)
    }
    if check.name in DETERMINISTIC_CHECKS:
        return EvalRoute.DETERMINISTIC
    return EvalRoute.LLM_DRIVEN
```

DETERMINISTIC은 LLM 호출 없이 즉시 결과. LLM_DRIVEN은 Judge Role(D7)의 system_prompt + output_schema를 사용해 호출.

---

## 6. LangGraph 매핑 표

| Blueprint 요소 | LangGraph 산출 |
|---|---|
| Role | `node` 함수. 시그니처 `(state) -> state`. 내부에서 `runtime.llm_call()` 호출 |
| ToolBinding | `node` 안에서 LangChain `bind_tools()` 또는 `ToolNode` |
| Topology = hierarchical | leader node + conditional edges → expert nodes → leader node loop |
| Topology = flat / pipeline | 선형 `add_edge` 체인 |
| Topology = dag | 위상정렬 후 `add_edge` 다중 분기 |
| Topology = debate | 상반된 두 node + 중재 node + 종료 conditional |
| State | `TypedDict` — WD 참조와 task별 임시 산출 |
| Termination | `END` 노드 또는 conditional edge → END |
| publish_wd | leader node의 후처리에서 `runtime.publish_wd()` 호출 |
| Lineage 기록 | callback handler가 `BaseCallbackHandler.on_tool_end`에서 자동 |

**골격 코드**:
```python
def compile_langgraph(blueprint, rule_set, runtime) -> StateGraph:
    sg = StateGraph(BlueprintState)
    for role in blueprint.roles:
        sg.add_node(role.id, make_node(role, runtime))
    # topology → edges
    for edge in blueprint.topology.edges:
        sg.add_edge(edge["from"], edge["to"])
    sg.set_entry_point(blueprint.topology.leader or blueprint.topology.edges[0]["from"])
    return sg.compile()
```

---

## 7. CrewAI 매핑 표

| Blueprint 요소 | CrewAI 산출 |
|---|---|
| Role | `Agent(role=..., goal=..., backstory=..., tools=[...], llm=...)` |
| ToolBinding | `Agent(tools=[langchain_tools])` (CrewAI는 langchain Tool 형식 수용) |
| Topology = hierarchical | `Process.hierarchical` + manager agent |
| Topology = flat / pipeline | `Process.sequential` |
| Topology = dag | task `context` 의존성으로 표현. `Task(context=[prev_task])` |
| Topology = debate | sequential 안에서 두 agent + 중재 task |
| State | Crew 메모리 + task `output_pydantic` |
| Termination | `max_iter`, 또는 task 시퀀스 자연 종료 |
| publish_wd | task의 `callback`에서 `runtime.publish_wd()` 호출 |

**골격 코드**:
```python
def compile_crewai(blueprint, rule_set, runtime) -> Crew:
    agents = [make_agent(r, runtime) for r in blueprint.roles]
    tasks = build_tasks_from_topology(blueprint.topology, agents, runtime)
    return Crew(agents=agents, tasks=tasks,
                process=topology_to_process(blueprint.topology.kind),
                memory=True)
```

---

## 8. Rule → 어댑터 적용 규칙

`CommonRuntime.consult_rules()`가 반환한 `CompiledRules` 사용 방식:

| 영역 | LangGraph 처리 | CrewAI 처리 |
|---|---|---|
| `prompt_snippets` | node 함수의 system_prompt 앞에 join("\n") | `Agent.backstory` 또는 LLM system 메시지에 append |
| `tool_constraints.deny` | node의 도구 바인딩에서 제외 | `Agent(tools=[...])`에서 제외 |
| `tool_constraints.allow_only_declared` | bound tools 화이트리스트 | 동일 |
| `tool_constraints.redact_output` | `runtime.llm_call`의 응답 후처리(공통 런타임) | 동일 (공통 런타임이 통일 처리) |
| `tool_constraints.process_requirement.insert_reviewer_step` | topology에 reviewer node 추가 | task 시퀀스에 reviewer task 삽입 |
| `tool_constraints.budget_caps` | `runtime.llm_call`이 caps 추적 | 동일 |
| `eval_checks` | publish 직후 공통 런타임이 Judge 디스패치 | 동일 |

---

## 9. Mock Compile 검증 — D8 DoD

부록 A의 Team A blueprint를 두 어댑터의 *mock compile*에 통과시켜 *코드 골격 텍스트*가 생성되어야 한다.

**Team A blueprint (YAML 발췌)**:
```yaml
purpose:
  id: research
  boundary_statement: "이 팀은 외부 자료 수집·요약·인용에만 집중하며, 분석/기획은 하지 않는다."
roles:
  - id: researcher_01
    capabilities: [research_web, summarize_long_doc, cite_management]
    tools: ...
  - id: data_curator
    capabilities: [data_cleaning, source_validation]
  - id: citation_checker
    capabilities: [fact_check, cite_management]
topology:
  kind: hierarchical
  leader: researcher_01
  edges:
    - { from: researcher_01, to: data_curator }
    - { from: data_curator, to: citation_checker }
    - { from: citation_checker, to: researcher_01 }
```

**LangGraph mock compile 출력 (텍스트 골격)**:
```python
sg = StateGraph(ResearchState)
sg.add_node("researcher_01", role_researcher_01)
sg.add_node("data_curator", role_data_curator)
sg.add_node("citation_checker", role_citation_checker)
sg.add_edge("researcher_01", "data_curator")
sg.add_edge("data_curator", "citation_checker")
sg.add_edge("citation_checker", "researcher_01")
sg.set_entry_point("researcher_01")
sg.add_conditional_edges("researcher_01", should_terminate,
                         {True: END, False: "data_curator"})
compiled = sg.compile()
```

**CrewAI mock compile 출력**:
```python
researcher_01 = Agent(role="researcher_01", goal="...", backstory="(boundary+rules)", tools=[...])
data_curator = Agent(role="data_curator", goal="...", backstory="...", tools=[...])
citation_checker = Agent(role="citation_checker", goal="...", backstory="...", tools=[...])
t1 = Task(description="수집 1차", agent=researcher_01, callback=publish_callback)
t2 = Task(description="정제", agent=data_curator, context=[t1], callback=publish_callback)
t3 = Task(description="인용 검수", agent=citation_checker, context=[t2], callback=publish_callback)
crew = Crew(agents=[researcher_01, data_curator, citation_checker],
            tasks=[t1, t2, t3],
            process=Process.hierarchical,
            memory=True)
```

**DoD**: 두 mock compile이 위 출력을 결정론적으로 생성. v0.3 PoC에서 실제 어댑터가 이 출력을 만들고, *임의의 mock LLM*으로 end-to-end 통과해야 한다.

---

## 10. 테스트 매트릭스 (v0.3 진입 후 즉시 사용)

| 테스트 | 입력 | 기대 결과 |
|---|---|---|
| compile_idempotency | 같은 Blueprint 두 번 컴파일 | 같은 그래프 구조 |
| publish_hash_stability | 같은 frontmatter+body 두 번 발행 | 같은 hash, version 미증가 |
| publish_version_bump | 다른 body 두 번 발행 | version + 1, 이전은 superseded |
| schema_violation_fails | 본문 H2 누락 | WD.status = failed |
| rule_compilation | base.cite_sources를 가진 research role | prompt_snippet에 인용 지시 포함 |
| tool_allowlist_blocks | 룰에 deny된 도구 호출 시도 | 차단 + 경고 trace |
| lineage_ancestors | 3단 체인 발행 후 조상 CTE | depth 1, 2, 3 모두 반환 |
| ir_neutrality | 같은 IR을 두 어댑터로 → 같은 lineage 모양·같은 hash 집합 | 동등 |

**ir_neutrality 테스트**가 본 시스템 설계의 *최후 검증*. 두 어댑터를 통과한 WD의 hash 집합이 동일해야 IR이 진짜 중립이다.

---

## 11. 인터페이스 안정성과 버전

이 명세는 `adapter_spec_v1` 로 태깅된다. 변경 시:
- **호환 변경**: 새 필드 추가, 새 어댑터 추가 → 마이너 (v1.1, v1.2...)
- **비호환 변경**: 기존 시그니처 변경, 책임 재분배 → 메이저 (v2)

v0.3 PoC 코드는 *adapter_spec_v1*에 매달려 있어야 한다. 변경되면 두 어댑터 + 모든 테스트가 동시 갱신되어야 한다.

---

## 12. D8 DoD 체크

- [x] 어댑터/런타임 책임 분담표 (§1)
- [x] 공통 함수 시그니처 (HarnessAdapter, CommonRuntime) (§2)
- [x] ToolBinding 추상 (Skill + MCP connector 통합) (§3)
- [x] Canonical form & hash 알고리즘 (§4)
- [x] Evaluator 두 경로 (deterministic vs LLM-driven) (§5)
- [x] LangGraph 매핑표 + 골격 코드 (§6)
- [x] CrewAI 매핑표 + 골격 코드 (§7)
- [x] Rule → 어댑터 적용 규칙 (§8)
- [x] Mock compile 검증 가능한 입력·기대 출력 (§9)
- [x] 테스트 매트릭스 8건 (§10)

**판정**: 어댑터 구현자가 본 문서 + Wave 1·2 산출만 받으면 v0.3 PoC 구현이 가능. D8 통과.

*문서 끝. v0.3 진입 가능.*
