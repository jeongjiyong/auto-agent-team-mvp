"""WD validation — frontmatter (jsonschema) + body H2 (regex). v0.2 D3 산출 사용."""
from __future__ import annotations
import json
import os
import re
import yaml
from jsonschema import Draft202012Validator

HERE = os.path.dirname(os.path.abspath(__file__))
V02_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "v0.2"))


class WDValidator:
    def __init__(self):
        with open(os.path.join(V02_DIR, "wd_v1_md.schema.json"), encoding="utf-8") as f:
            self.fm_schema = json.load(f)
        with open(os.path.join(V02_DIR, "wd_v1_md_body_sections.yaml"), encoding="utf-8") as f:
            self.body_rules = yaml.safe_load(f)
        self.fm_validator = Draft202012Validator(self.fm_schema)

    def validate(self, frontmatter: dict, body_md: str) -> list[str]:
        errs: list[str] = []
        # 1. frontmatter
        for e in sorted(self.fm_validator.iter_errors(frontmatter), key=lambda x: x.path):
            path = "/".join(str(p) for p in e.path) or "(root)"
            errs.append(f"frontmatter {path}: {e.message}")

        # 2. body
        purpose = frontmatter.get("purpose")
        rules = (self.body_rules.get("purposes") or {}).get(purpose) if purpose else None
        if not rules:
            errs.append(f"body: purpose '{purpose}' 본문 규칙 없음")
            return errs

        # H1
        lines = body_md.split("\n")
        first_meaningful = next((ln for ln in lines if ln.strip()), "")
        if not re.match(r"^#\s+\S", first_meaningful):
            errs.append("body: H1 (title)이 첫 줄에 없음")

        # blockquote
        h1_idx = next((i for i, ln in enumerate(lines) if re.match(r"^#\s+\S", ln)), -1)
        if h1_idx >= 0:
            j = h1_idx + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j >= len(lines) or not lines[j].startswith(">"):
                errs.append("body: H1 직후 summary blockquote(>)이 없음")
            elif not re.sub(r"^>\s*", "", lines[j]).strip():
                errs.append("body: summary blockquote가 비어 있음")

        # H2 sections
        sections = self._parse_h2(body_md)
        section_by = {s["name"]: s for s in sections}
        for required in rules["required_h2"]:
            if required not in section_by:
                errs.append(f"body: 필수 H2 '{required}' 누락 (purpose={purpose})")
            elif not section_by[required]["body"].strip():
                errs.append(f"body: H2 '{required}' 본문이 비어 있음")

        # list_h2 min_items
        for h2name, spec in (rules.get("list_h2") or {}).items():
            min_items = (spec or {}).get("min_items", 0)
            if min_items <= 0:
                continue
            sec = section_by.get(h2name)
            if not sec:
                continue
            bullets = [ln for ln in sec["body"].split("\n") if re.match(r"^\s*[-*]\s+\S", ln)]
            if len(bullets) < min_items:
                errs.append(f"body: H2 '{h2name}' 불릿 ≥{min_items} 필요 (현재 {len(bullets)}건)")

        return errs

    @staticmethod
    def _parse_h2(md: str) -> list[dict]:
        out = []
        cur = None
        for line in md.split("\n"):
            m = re.match(r"^##\s+(.+?)\s*$", line)
            if m:
                if cur:
                    out.append(cur)
                cur = {"name": m.group(1).strip(), "body": ""}
            elif cur is not None:
                cur["body"] += line + "\n"
        if cur:
            out.append(cur)
        return out
