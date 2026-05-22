"""LLM 응답 파서 — v1.1 W1.

실 LLM은 산출을 다양한 형태로 반환한다:
  (a) 정상 JSON: {"frontmatter": {...}, "body_md": "..."}
  (b) Fenced JSON: ```json\n{...}\n```
  (c) .wd.md 그대로: ---\n...\n---\n\n# title\n...
  (d) Markdown only (frontmatter 없음): # title\n...
  (e) 깨진 응답 (JSON escape 에러, 부분 텍스트 등)

본 파서는 위 5종 모두에서 *최선의 노력*으로 (frontmatter_dict, body_md_str)을 추출.
파싱 실패 시에도 fallback으로 빈 frontmatter + 전체 text를 body로 반환 (publish_wd가 검증 실패로 처리).
"""
from __future__ import annotations
import json
import re
import yaml
from dataclasses import dataclass


@dataclass
class ParseResult:
    frontmatter: dict
    body_md: str
    strategy: str          # 어떤 전략이 성공했는지 (감사·디버그)
    ok: bool               # frontmatter + body 모두 추출했는가
    raw_text: str          # 원본 (감사)


_FENCE_RE = re.compile(r"```(?:json|yaml|markdown)?\s*\n(.*?)\n```", re.DOTALL)
_WDMD_FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def parse(text: str) -> ParseResult:
    """LLM 응답을 최선 노력으로 파싱."""
    s = text.strip()

    # Strategy A — pure JSON with keys
    fm, body = _try_json_with_keys(s)
    if fm is not None or body:
        return ParseResult(fm or {}, body or "", "pure_json", bool(fm and body), text)

    # Strategy B — fenced JSON
    for m in _FENCE_RE.finditer(s):
        inner = m.group(1).strip()
        fm, body = _try_json_with_keys(inner)
        if fm is not None or body:
            return ParseResult(fm or {}, body or "", "fenced_json",
                               bool(fm and body), text)

    # Strategy C — .wd.md frontmatter delimiter
    m = _WDMD_FM_RE.match(s)
    if m:
        try:
            fm = yaml.safe_load(m.group(1)) or {}
            body = m.group(2).strip()
            return ParseResult(fm, body, "wd_md", bool(fm or body), text)
        except yaml.YAMLError:
            pass  # fall through

    # Strategy D — markdown only (no frontmatter)
    if s.startswith("#") or "## " in s:
        return ParseResult({}, s, "markdown_only", True, text)

    # Strategy E — fallback (raw text as body)
    return ParseResult({}, s, "fallback_raw", False, text)


def _try_json_with_keys(text: str) -> tuple[dict | None, str | None]:
    """JSON 파싱 시도. {'frontmatter': ..., 'body_md': ...} 형태면 반환."""
    if not text:
        return None, None
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        # tolerant: trailing comma, single quotes 등 일부 흔한 오류 복구 시도
        obj = _try_tolerant_json(text)
    if not isinstance(obj, dict):
        return None, None
    fm = obj.get("frontmatter")
    body = obj.get("body_md") or obj.get("body") or obj.get("content")
    if isinstance(fm, dict) and isinstance(body, str):
        return fm, body
    if isinstance(body, str):
        return {}, body
    return None, None


def _try_tolerant_json(text: str) -> dict | None:
    """관용적 JSON 복구 — trailing comma 제거, 단일 따옴표 -> 더블."""
    # trailing comma 제거
    cleaned = re.sub(r",\s*([}\]])", r"\1", text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # 단일 따옴표 -> 더블 (위험하지만 마지막 시도)
    cleaned2 = re.sub(r"'([^']*)':", r'"\1":', cleaned)
    cleaned2 = re.sub(r":\s*'([^']*)'", r': "\1"', cleaned2)
    try:
        return json.loads(cleaned2)
    except json.JSONDecodeError:
        return None


def reinforce_prompt_for_retry(original_user_prompt: str) -> str:
    """재시도 시 system_prompt 끝에 추가할 강조문."""
    return (
        original_user_prompt
        + "\n\n[STRICT OUTPUT FORMAT]\n"
        "Return ONLY a JSON object with exactly these keys:\n"
        '  - "frontmatter": object with WD metadata (sources/options/etc.)\n'
        '  - "body_md": string with H1 title, blockquote summary, and required H2 sections\n'
        "Do not wrap in markdown code fences. Do not add any prose outside the JSON."
    )
