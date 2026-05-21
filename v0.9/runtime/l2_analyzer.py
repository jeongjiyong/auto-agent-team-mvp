"""L2 Analyzer — ProjectSpec → Capability Demand + Task DAG + Purpose 분해.

W4의 L2. Closed set capability ontology (D1) 강제로 환각 차단.
"""
from __future__ import annotations
import os
import yaml
import re
from dataclasses import dataclass, field

from .l1_ingestor import ProjectSpec


@dataclass
class L2Output:
    purposes: list[str] = field(default_factory=list)
    capability_demand: dict = field(default_factory=dict)   # cap_id -> required/optional/not_needed
    tasks: list[dict] = field(default_factory=list)         # [{id, description, purpose, capabilities, depends_on, output_doc_id}]
    open_questions: list[str] = field(default_factory=list)


# ── Capability ontology 적재 (D1)
def load_capability_ontology(v02_dir: str) -> dict:
    path = os.path.join(v02_dir, "core_capabilities.yaml")
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return {c["id"]: c for c in data["capabilities"]}


# ── 키워드 → capability 매핑 (closed-set 강제용)
CAP_KEYWORDS = {
    "research_web": ["리서치", "조사", "외부 자료", "공개 문서", "research"],
    "summarize_long_doc": ["요약", "summary", "백서", "보고서 요약"],
    "cite_management": ["인용", "citation", "출처 관리"],
    "source_validation": ["출처", "신뢰성", "검증", "validation"],
    "data_cleaning": ["데이터 정제", "data cleaning", "정규화"],
    "statistical_analysis": ["통계", "정량 분석", "statistical"],
    "chart_authoring": ["차트", "그래프", "시각화", "chart"],
    "insight_extraction": ["인사이트", "insight"],
    "critique": ["검수", "비판", "review"],
    "fact_check": ["사실 확인", "fact check", "정합"],
    "strategy_drafting": ["전략", "strategy"],
    "prioritization": ["우선순위", "priorit"],
    "roadmap_authoring": ["로드맵", "roadmap"],
    "risk_analysis": ["리스크", "risk"],
    "requirements_elicitation": ["요구사항", "requirement"],
    "architecture_design": ["아키텍처", "architecture"],
    "ui_wireframe": ["와이어프레임", "UI 설계", "wireframe"],
    "api_design": ["API 설계", "API design"],
    "trade_off_analysis": ["트레이드오프", "trade-off"],
    "code_python": ["python", "파이썬"],
    "code_typescript_js": ["typescript", "javascript", "react"],
    "code_general": ["코드", "구현", "implementation"],
    "code_review": ["코드 리뷰", "code review"],
    "debugging": ["디버깅", "debug"],
    "unit_test_author": ["단위 테스트", "unit test"],
    "integration_test_author": ["통합 테스트", "integration test"],
    "defect_triage": ["결함", "버그", "defect"],
    "docs_authoring": ["문서 작성", "document"],
    "release_packaging": ["릴리스", "release"],
    "stakeholder_briefing": ["브리핑", "briefing", "exec summary"],
}


# Purpose 키워드
PURPOSE_KEYWORDS = {
    "research":    ["리서치", "조사", "자료 수집"],
    "analysis":    ["분석", "인사이트", "통계"],
    "planning":    ["기획", "전략", "로드맵"],
    "design":      ["설계", "아키텍처", "와이어프레임"],
    "development": ["개발", "구현", "코드"],
    "testing":     ["테스트", "검증", "QA"],
    "delivery":    ["릴리스", "배포", "최종본"],
}


def analyze(spec: ProjectSpec, *, v02_dir: str) -> L2Output:
    ontology = load_capability_ontology(v02_dir)
    text = spec.raw_text.lower()

    # 1. Capability demand — closed set
    demand = {}
    for cap_id, kws in CAP_KEYWORDS.items():
        if cap_id not in ontology:
            continue
        hit = any(kw.lower() in text for kw in kws)
        if hit:
            demand[cap_id] = "required"
        # 명시 안 됨은 not_needed (LLM이 추가하려면 사용자 승인 필요)

    # 2. Purposes — 텍스트에서 어떤 단계가 등장하는지
    purposes = []
    for p, kws in PURPOSE_KEYWORDS.items():
        if any(kw.lower() in text for kw in kws):
            purposes.append(p)
    if not purposes:
        # 명시 단어가 없으면 deliverables 추측
        d_text = " ".join(spec.deliverables).lower()
        if "보고서" in d_text or "리포트" in d_text or "report" in d_text:
            purposes.append("research")
            purposes.append("analysis")
            purposes.append("delivery")

    # 3. Task DAG — Purpose 별로 *1 task (대표)* 생성
    tasks = []
    prev = None
    for p in purposes:
        # 해당 purpose에 필요한 capability 추출
        from runtime.l3_composer import PURPOSE_CAP_HINT
        caps_in_p = [c for c in demand if c in PURPOSE_CAP_HINT.get(p, set())]
        if not caps_in_p:
            caps_in_p = [c for c in demand if c in CAP_KEYWORDS]
        task_id = f"task_{p}_1"
        tid = {
            "id": task_id,
            "description": f"{p} 단계 — {', '.join(caps_in_p[:3]) or '기본'}",
            "purpose": p,
            "capabilities": caps_in_p,
            "depends_on": [prev] if prev else [],
            "output_doc_id": f"{p}_pack" if p == "research" else f"{p}_report",
        }
        tasks.append(tid)
        prev = task_id

    open_qs = []
    if not purposes:
        open_qs.append("어떤 Purpose 단계가 필요한지 명세에서 추출 불가 — 사용자 확인 필요.")
    if not demand:
        open_qs.append("필요한 capability를 ontology에서 매칭하지 못함 — 키워드를 보강하거나 사용자 명시 필요.")

    return L2Output(
        purposes=purposes,
        capability_demand=demand,
        tasks=tasks,
        open_questions=open_qs,
    )
