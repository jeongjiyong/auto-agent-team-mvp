"""Canonical form + hash (adapter_spec §4)."""
from __future__ import annotations
import hashlib
import re
import yaml


def _sort_recursive(obj):
    if isinstance(obj, dict):
        return {k: _sort_recursive(obj[k]) for k in sorted(obj.keys())}
    if isinstance(obj, list):
        return [_sort_recursive(v) for v in obj]
    return obj


def canonical_frontmatter(fm: dict) -> str:
    sorted_fm = _sort_recursive(fm)
    text = yaml.safe_dump(sorted_fm, allow_unicode=True, sort_keys=True,
                         default_flow_style=False, width=10_000)
    # strip trailing whitespace per line
    lines = [ln.rstrip() for ln in text.split("\n")]
    return "\n".join(lines).rstrip("\n") + "\n"


def canonical_body(body: str) -> str:
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = "\n".join(line.rstrip() for line in body.split("\n"))
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip("\n") + "\n"


def compute_hash(canonical_fm: str, canonical_body_text: str) -> str:
    payload = canonical_fm + "\n---BODY---\n" + canonical_body_text
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def assemble_wd_md(canonical_fm: str, canonical_body_text: str) -> str:
    """완성된 .wd.md 파일 본문 생성."""
    return f"---\n{canonical_fm}---\n\n{canonical_body_text}"
