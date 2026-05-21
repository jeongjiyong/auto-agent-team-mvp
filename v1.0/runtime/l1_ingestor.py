"""L1 Spec Ingestor — text -> ProjectSpec."""
from __future__ import annotations
import re
from dataclasses import dataclass, field


@dataclass
class ProjectSpec:
    title: str
    summary: str
    goals: list = field(default_factory=list)
    deliverables: list = field(default_factory=list)
    constraints: list = field(default_factory=list)
    domain_tags: list = field(default_factory=list)
    raw_text: str = ""


def _bullets_under(lines, marker_regex):
    out = []
    i = 0
    while i < len(lines):
        if re.search(marker_regex, lines[i], re.IGNORECASE):
            i += 1
            while i < len(lines):
                m = re.match(r"^\s*[-*]\s+(.+)$", lines[i])
                if m:
                    out.append(m.group(1).strip())
                    i += 1
                elif lines[i].strip() == "":
                    i += 1
                else:
                    break
            break
        i += 1
    return out


def ingest(text):
    lines = text.strip().split("\n")
    # title
    title = ""
    for ln in lines:
        m = re.match(r"^#\s+(.+)$", ln.strip())
        if m:
            title = m.group(1).strip()
            break
    if not title:
        title = lines[0].strip() if lines else "(untitled)"
    title = title.lstrip("# ").strip()
    # summary
    paras = []
    cur = []
    for ln in lines:
        if ln.strip().startswith("#"):
            continue
        if ln.strip() == "":
            if cur:
                paras.append(" ".join(cur).strip())
                cur = []
        else:
            cur.append(ln.strip())
    if cur:
        paras.append(" ".join(cur).strip())
    summary = paras[0] if paras else ""
    sentences = re.split(r"(?<=[.!?])\s+", summary)
    summary = " ".join(sentences[:3]).strip()

    goals = _bullets_under(lines, r"^\s*#+\s*(목표|goal|objective)")
    deliverables = _bullets_under(lines, r"^\s*#+\s*(산출물|deliverable|결과물)")
    constraints = _bullets_under(lines, r"^\s*#+\s*(제약|constraint|기한|deadline)")

    KNOWN_TAGS = {
        "fintech": ["결제", "fintech", "payment", "은행", "송금"],
        "sea": ["동남아", "베트남", "인도네시아", "태국", "필리핀"],
        "latam": ["라틴아메리카", "남미"],
        "healthcare": ["의료", "헬스케어", "임상"],
        "market_research": ["시장 리서치", "시장 조사", "market research"],
        "saas": ["saas", "B2B"],
        "ai": ["AI", "머신러닝", "LLM"],
        "policy": ["정책", "policy", "규제"],
        "hr": ["채용", "HR", "recruit"],
    }
    tl = text.lower()
    tags = []
    for tag, kws in KNOWN_TAGS.items():
        for kw in kws:
            if kw.lower() in tl:
                tags.append(tag)
                break
    return ProjectSpec(
        title=title, summary=summary,
        goals=goals, deliverables=deliverables, constraints=constraints,
        domain_tags=sorted(set(tags)),
        raw_text=text,
    )
