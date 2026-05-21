"""L3 Team Composer — L2 Output → TeamBlueprint (단일 Purpose) 또는 Mission (멀티).

W4의 L3. Purpose × Capability 매트릭스(D5)를 강제로 적용.
"""
from __future__ import annotations
import os
import csv
import yaml
from dataclasses import dataclass, field

from .l2_analyzer import L2Output


# Purpose별 capability 힌트 (D5 매트릭스의 'allow' 셀 기반)
PURPOSE_CAP_HINT = {
    "research":    {"research_web", "summarize_long_doc", "cite_management", "source_validation", "data_cleaning", "fact_check"},
    "analysis":    {"statistical_analysis", "chart_authoring", "insight_extraction", "critique", "fact_check", "summarize_long_doc"},
    "planning":    {"strategy_drafting", "prioritization", "roadmap_authoring", "risk_analysis", "docs_authoring", "stakeholder_briefing"},
    "design":      {"requirements_elicitation", "architecture_design", "ui_wireframe", "api_design", "trade_off_analysis"},
    "development": {"code_python", "code_typescript_js", "code_general", "code_review", "debugging"},
    "testing":     {"unit_test_author", "integration_test_author", "defect_triage", "critique"},
    "delivery":    {"docs_authoring", "release_packaging", "stakeholder_briefing", "chart_authoring"},
}


def load_matrix(v02_dir: str) -> dict:
    """capability_purpose_matrix.csv → {cap_id: {purpose: 'allow'|'warn'|'deny'}}"""
    path = os.path.join(v02_dir, "capability_purpose_matrix.csv")
    out = {}
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cap = row["capability_id"]
            out[cap] = {k: v for k, v in row.items() if k != "capability_id"}
    return out


def caps_allowed_for(purpose: str, capabilities: list[str], matrix: dict) -> list[str]:
    """deny는 제거, warn은 *유지하되 경고* (PoC는 통과)."""
    return [c for c in capabilities if matrix.get(c, {}).get(purpose) != "deny"]


def compose_team_for_purpose(purpose: str, capabilities: list[str], matrix: dict) -> dict:
    """단일 Purpose 팀의 Blueprint dict 생성."""
    allowed = caps_allowed_for(purpose, capabilities, matrix)
    # 간단한 Role clustering — capabilities를 2~3 그룹으로 묶기
    # PoC: capability 1개당 role 1개 또는 leader + reviewer 패턴
    # critique/fact_check가 있으면 reviewer 분리
    reviewer_caps = [c for c in allowed if c in ("critique", "fact_check")]
    worker_caps = [c for c in allowed if c not in reviewer_caps]
    roles = []
    if worker_caps:
        roles.append({
            "id": f"{purpose}_worker",
            "name": f"{purpose.capitalize()} Worker",
            "responsibility": f"{purpose} 단계의 주 작업 수행",
            "capabilities": worker_caps,
            "system_prompt_template": (
                "[당신의 책임]\n{role_responsibility}\n"
                "[팀 경계]\n{purpose_boundary}\n"
                "[시스템 룰]\n{rules_block}\n"
                "[도구] {tools_summary}\n"
                "[입력] {handoff_context}\n"
                "[출력] {output_schema_summary}\n"
            ),
        })
    if reviewer_caps:
        roles.append({
            "id": f"{purpose}_reviewer",
            "name": f"{purpose.capitalize()} Reviewer",
            "responsibility": f"{purpose} 단계 산출물의 검수",
            "capabilities": reviewer_caps,
            "system_prompt_template": (
                "[당신의 책임]\n{role_responsibility}\n"
                "[팀 경계]\n{purpose_boundary}\n"
                "[시스템 룰]\n{rules_block}\n"
                "[도구] {tools_summary}\n"
                "[입력] {handoff_context}\n"
                "[출력] {output_schema_summary}\n"
            ),
        })
    if not roles:
        roles.append({
            "id": f"{purpose}_default",
            "name": f"{purpose.capitalize()} Default",
            "responsibility": f"{purpose} 기본 처리",
            "capabilities": allowed or ["docs_authoring"],
            "system_prompt_template": (
                "[당신의 책임]\n{role_responsibility}\n"
                "[팀 경계]\n{purpose_boundary}\n"
                "[시스템 룰]\n{rules_block}\n"
                "[입력] {handoff_context}\n"
                "[출력] {output_schema_summary}\n"
            ),
        })

    # Topology
    if len(roles) == 1:
        topology = {"kind": "flat", "leader": roles[0]["id"], "edges": []}
    else:
        edges = [{"from": roles[0]["id"], "to": roles[1]["id"]}]
        topology = {"kind": "flat", "leader": roles[0]["id"], "edges": edges}

    return {
        "purpose": {
            "id": purpose,
            "boundary_statement": f"이 팀은 {purpose} 단계의 작업만 수행하며 다른 Purpose의 작업은 다른 팀이 담당한다.",
            "out_of_scope": [],
        },
        "roles": roles,
        "topology": topology,
        "execution_plan": {
            "tasks": [
                {
                    "id": f"{purpose}_t1",
                    "description": f"{purpose} 작업 — {', '.join(worker_caps[:3]) or '기본'}",
                    "role_id": roles[0]["id"],
                    "output_doc_id": f"{purpose}_pack_draft" if purpose == "research" else f"{purpose}_report_draft",
                    "depends_on": [],
                },
            ] + (
                [{
                    "id": f"{purpose}_t2",
                    "description": f"{purpose} 검수",
                    "role_id": roles[-1]["id"],
                    "output_doc_id": f"{purpose}_pack" if purpose == "research" else f"{purpose}_report",
                    "depends_on": [f"{purpose}_t1"],
                }] if len(roles) > 1 else []
            ),
            "waves": [[f"{purpose}_t1"]] + ([[f"{purpose}_t2"]] if len(roles) > 1 else []),
        },
    }


def compose(l2: L2Output, *, v02_dir: str) -> dict:
    """L2 출력에서 Mission(또는 단일 Team) 생성.
    반환: {'mission_id', 'teams': [...team_blueprint_dict]}
    """
    matrix = load_matrix(v02_dir)
    teams = []
    for purpose in l2.purposes:
        # 해당 purpose에 매칭되는 capability만
        caps = [c for c in l2.capability_demand
                if c in PURPOSE_CAP_HINT.get(purpose, set()) or l2.capability_demand[c] == "required"]
        if not caps:
            caps = list(l2.capability_demand.keys())
        bp = compose_team_for_purpose(purpose, caps, matrix)
        bp["version"] = "0.1.5"
        bp["project_ref"] = "auto_generated"
        teams.append(bp)
    return {
        "mission_id": "auto_mission",
        "teams": teams,
        "open_questions": l2.open_questions,
    }
