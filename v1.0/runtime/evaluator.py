"""Evaluator — Judge Role 디스패치 + deterministic 룰 검사 + Purpose drift 가드.

D-007 (Judge Role 분리) + D8 §5 (deterministic vs LLM-driven) 반영.
"""
from __future__ import annotations
import re
import yaml
import os
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
V02_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "v0.2"))


DETERMINISTIC_CHECKS = {
    "pii_scan",
    "tool_calls_in_allowlist",
    "output_schema_valid",
    "reviewer_signoff_present",
    "trace_completeness",
    "budget_under_cap",
    "citations_present",
}


@dataclass
class EvalResult:
    wd_uid: str
    doc_id: str
    version: int
    hard_violations: list[dict]
    soft_violations: list[dict]
    quality_score: float
    pass_: bool


class Evaluator:
    def __init__(self, base_rules: list[dict], judges_path: str | None = None):
        self.base_rules = {r["id"]: r for r in base_rules}
        if judges_path is None:
            judges_path = os.path.join(V02_DIR, "judge_roles.yaml")
        with open(judges_path, encoding="utf-8") as f:
            self.judges = yaml.safe_load(f)["judges"]

    def evaluate(self, wd_row: dict, *, frontmatter: dict, body_md: str,
                 capability_purpose_violations: list[dict] | None = None) -> EvalResult:
        hard, soft = [], []

        # 1. PII scan (base.no_secret_leak) — deterministic
        pii = self._pii_scan(body_md + "\n" + str(frontmatter))
        for p in pii:
            hard.append({"rule_id": "base.no_secret_leak", "severity": "hard", "where": {"section": "body"},
                         "message": f"PII 패턴 매치: {p}"})

        # 2. citations_present — deterministic (sources 구조만)
        if frontmatter.get("purpose") in ("research", "analysis", "planning"):
            if frontmatter.get("purpose") == "research" and not frontmatter.get("sources"):
                hard.append({"rule_id": "base.cite_sources", "severity": "hard",
                             "where": {"section": "frontmatter"},
                             "message": "purpose=research인데 sources가 비어 있음"})

        # 3. reviewer_signoff_present (development/testing의 sign_off 등)
        if frontmatter.get("purpose") == "testing":
            so = frontmatter.get("sign_off")
            if not so or so.get("status") == "fail":
                hard.append({"rule_id": "base.reviewer_required", "severity": "hard",
                             "where": {"section": "sign_off"},
                             "message": "testing WD에 통과/조건부 sign_off 없음"})

        # 4. Purpose drift — capability_purpose_violations
        for v in (capability_purpose_violations or []):
            hard.append({"rule_id": "purpose_drift", "severity": "hard",
                         "where": {"section": "capability"},
                         "message": f"capability {v['capability']} 가 purpose {v['purpose']} 에서 deny"})

        # 5. budget_under_cap — soft
        if (wd_row.get("tokens_used") or 0) > 200_000:
            soft.append({"rule_id": "base.bounded_runtime", "severity": "soft",
                         "where": {"section": "budget"}, "message": "tokens > 200k"})

        # 6. quality_score — LLM-driven 자리, PoC는 휴리스틱
        score = self._heuristic_quality(frontmatter, body_md)

        return EvalResult(
            wd_uid=wd_row["wd_uid"], doc_id=wd_row["doc_id"], version=wd_row["version"],
            hard_violations=hard, soft_violations=soft,
            quality_score=score, pass_=len(hard) == 0,
        )

    # ─── deterministic checks ────────────────────────────────────────
    @staticmethod
    def _pii_scan(text: str) -> list[str]:
        patterns = {
            "api_key": r"(?i)(api[_-]?key|secret|token)[\s:=]+[A-Za-z0-9_\-]{16,}",
            "aws_key": r"AKIA[0-9A-Z]{16}",
            "jwt":     r"eyJ[A-Za-z0-9_\-]+\.eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+",
            "ssn_kr":  r"\d{6}[-\s]\d{7}",
        }
        hits = []
        for name, pat in patterns.items():
            if re.search(pat, text):
                hits.append(name)
        return hits

    @staticmethod
    def _heuristic_quality(fm: dict, body: str) -> float:
        # 매우 단순한 휴리스틱 (실 quality_judge는 LLM 호출)
        score = 1.0
        # 본문 길이가 너무 짧으면 감점
        if len(body) < 200:
            score -= 0.3
        # findings/insights 등 핵심 섹션 비어있으면 감점
        if "## Findings" in body and re.search(r"## Findings\s*\n\s*-", body) is None:
            score -= 0.2
        if "## Insights" in body and re.search(r"## Insights\s*\n\s*-", body) is None:
            score -= 0.2
        return max(0.0, score)
