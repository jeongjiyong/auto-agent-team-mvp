"""Read/write .wd.md files."""
from __future__ import annotations
import re
import yaml


_FM_DELIM = re.compile(r"^---\s*$", re.MULTILINE)


def parse_wd_md(text: str) -> tuple[dict, str]:
    """Returns (frontmatter_dict, body_md)."""
    if not text.startswith("---"):
        raise ValueError("WD file must start with '---' frontmatter delimiter")
    parts = text.split("\n", 1)[1]  # everything after first line
    # find next delimiter
    end_match = re.search(r"\n---\s*\n", parts)
    if not end_match:
        raise ValueError("Closing frontmatter delimiter '---' not found")
    fm_text = parts[:end_match.start()]
    body = parts[end_match.end():]
    fm = yaml.safe_load(fm_text) or {}
    return fm, body.lstrip("\n")


def serialize_wd_md(canonical_fm: str, canonical_body: str) -> str:
    return f"---\n{canonical_fm}---\n\n{canonical_body}"
