# WD 포맷 비교 — JSON vs Markdown vs Hybrid

> **목적**: Wave 2 진입 전, Work Document의 직렬화 포맷을 *재검토*. 현재 D3는 pure JSON이다. Markdown 단독, 그리고 **Frontmatter + Markdown 하이브리드** 두 가지를 비교해 권고안 제시.
>
> **이 시점에 검토하는 이유**: 어댑터(D8, v0.3)가 아직 안 짜져 있어 *format 결정 변경 비용이 가장 낮다*. 일단 어댑터를 만들고 나서 바꾸면 두 어댑터 다 손봐야 한다.

---

## 1. 한눈 비교

| 축 | A. Pure JSON (현재) | B. Pure Markdown | C. Frontmatter + Markdown (Hybrid) |
|---|---|---|---|
| Author 친화도 (LLM 출력 품질) | 낮음 — 긴 본문에서 escape 사고 잦음 | **높음** — LLM이 native로 markdown 잘 씀 | **높음** — 본문이 markdown |
| Reader 친화도 (사람) | 낮음 — `\n` 가득 | **높음** | **높음** |
| Reader 친화도 (다음 Agent) | 좋음 (struct 접근) | 보통 (텍스트 그대로 읽음) | **좋음** (frontmatter struct + 본문 텍스트) |
| 스키마 강제 (필수 섹션) | **강함** — ajv | 약함 — 정규식·LLM 파서 | **강함** — frontmatter는 ajv, 섹션은 정규식 |
| 메타데이터 정확성 (날짜·hash·doc_id·inputs) | **강함** — 원자 타입 그대로 | 약함 — 텍스트로 변환 시 모호 | **강함** — frontmatter는 JSON/YAML 그대로 |
| 풍부한 표현 (표·코드·다이어그램·이미지) | 약함 — 별도 artifact ref로만 | **강함** — inline | **강함** — inline |
| 최종 산출물(Artifact)과의 거리 | 멀다 — 별도 렌더 필요 | **0에 가깝다** — 본문 그대로 보고서 | **가깝다** — 본문이 그대로 deliverable |
| Hash 결정성 | **결정적** | 어렵다 — whitespace·인코딩 정규화 필요 | 가능 — canonical form 정의로 해결 |
| Diff·버전관리 친화도 | 보통 (JSON pretty-print 가정) | **높음** | **높음** |
| 어댑터 변환 비용 | 낮음 | 중간 (markdown 파서 추가) | 중간 (frontmatter + markdown 파서) |
| LLM 호출 토큰 효율 | 낮음 — 키·따옴표·escape 토큰 다 비용 | **높음** | **높음** |

---

## 2. 같은 WD를 세 포맷으로 — 직관 비교

### A. Pure JSON (현재 D3)
```json
{
  "doc_id": "research_pack_sea_payment",
  "version": 1,
  "status": "final",
  "producer": { "team_id": "team_research", "role_id": "researcher_01", "task_id": "task_a4" },
  "content": {
    "title": "동남아 결제 시장 1차 리서치 팩",
    "summary": "베트남·인도네시아·태국·필리핀 결제 시장의 규제·점유율·사용 행태를 1차 자료 위주로 정리.",
    "purpose": "research",
    "sections": {
      "scope": "VN/ID/TH/PH 4개국, 2023-2025 결제 규제 + 톱5 사업자 + 사용자 행태.",
      "methodology": "각국 중앙은행·핀테크 협회 공식 문서 중심, 시장 점유율은 공개 보고서 교차 검증.",
      "sources": [{"title":"...","url":"..."}],
      "findings": ["...","...","..."],
      "gaps": ["...","..."]
    }
  },
  "hash": "..."
}
```
- 본문 문단이 길어지면 `\n` 잔치. LLM이 한 글자 잘못 escape하면 전체 파일 invalid.

### B. Pure Markdown (frontmatter 없음)
```markdown
# 동남아 결제 시장 1차 리서치 팩
> 베트남·인도네시아·태국·필리핀 결제 시장의 규제·점유율·사용 행태를 1차 자료 위주로 정리.

## scope
VN/ID/TH/PH 4개국, 2023-2025 결제 규제 + 톱5 사업자 + 사용자 행태.

## methodology
각국 중앙은행·핀테크 협회 공식 문서 중심, 시장 점유율은 공개 보고서 교차 검증.

## sources
- Bank Indonesia Payment System Report 2024 (https://www.bi.go.id/...)
- BOT Payment Statistics 2025 (https://www.bot.or.th/...)

## findings
- VN/ID는 QR 기반 instant payment 보급이 빠르고 ...
- TH PromptPay 사용자 비중이 성인 인구의 80%를 상회.
- PH는 e-wallet 양강(GCash/Maya)이 시장의 상당 비중을 점유.

## gaps
- 라오스/캄보디아 데이터는 본 리서치 범위에서 제외됨.
- 각국 가맹점 수수료 구조는 공개 데이터 부족으로 미확인.
```
- 읽기 좋지만 *메타데이터*(doc_id, version, producer, hash, inputs, rules_applied)가 사라졌다. 메타가 본문에 섞이면 파싱이 취약하고 lineage 불완전.

### C. Hybrid — Frontmatter (YAML 또는 JSON) + Markdown
```markdown
---
doc_id: research_pack_sea_payment
version: 1
status: final
created_at: 2026-05-21T09:00:00Z
updated_at: 2026-05-21T09:30:00Z
producer:
  mission_id: m_sea_payment_2026q3
  team_id: team_research
  role_id: researcher_01
  task_id: task_a4
consumers: [task_b1]
inputs: []
purpose: research
sources:
  - title: Bank Indonesia Payment System Report 2024
    url: https://www.bi.go.id/example
    accessed_at: 2026-05-20T12:00:00Z
  - title: BOT Payment Statistics 2025
    url: https://www.bot.or.th/example
    accessed_at: 2026-05-20T13:00:00Z
rules_applied: [base.cite_sources, base.no_fabrication, base.schema_conformance]
hash: a1b2c3...
schema_ref: wd_v1_md.schema.json
---

# 동남아 결제 시장 1차 리서치 팩

> 베트남·인도네시아·태국·필리핀 결제 시장의 규제·점유율·사용 행태를 1차 자료 위주로 정리.

## Scope
VN/ID/TH/PH 4개국, 2023-2025 결제 규제 + 톱5 사업자 + 사용자 행태.

## Methodology
각국 중앙은행·핀테크 협회 공식 문서 중심, 시장 점유율은 공개 보고서 교차 검증.

## Findings
- VN/ID는 QR 기반 instant payment 보급이 빠르고 정부 인프라가 표준 주도.
- TH PromptPay 사용자 비중이 성인 인구의 80%를 상회.
- PH는 e-wallet 양강(GCash/Maya)이 시장의 상당 비중을 점유.

## Gaps
- 라오스/캄보디아 데이터는 본 리서치 범위에서 제외됨.
- 각국 가맹점 수수료 구조는 공개 데이터 부족으로 미확인.
```

> **핵심 관찰**: hybrid에서 *복잡 타입(sources 등)은 frontmatter*에, *서술 섹션(Scope/Methodology/Findings/Gaps)은 markdown 본문*에 둔다. 둘 다 잘하는 일을 시킴.

---

## 3. 핵심 검토 포인트 5가지

### 3.1 "다음 Agent가 받을 입력"으로서 무엇이 가장 자연스러운가
- 다음 Agent는 LLM이다. **LLM은 markdown 본문을 그대로 읽는 게 훨씬 자연스럽다** (학습 데이터의 대부분이 markdown 형태). JSON은 키와 따옴표 토큰이 *읽기 노이즈*가 된다.
- 메타데이터(producer/inputs/rules_applied)는 다음 Agent가 *읽지 않는다*. 시스템이 라우팅·lineage에 쓸 뿐. 그래서 frontmatter로 분리하는 게 합리적.

### 3.2 "최종 산출물"과의 거리
- 부록 A는 결국 *Word/PDF 보고서*가 deliverable. JSON으로 만들었다가 다시 markdown으로 변환하는 단계가 *낭비*다.
- Hybrid에서 *본문이 곧 보고서 초안*이라 변환 비용이 최소.

### 3.3 스키마 강제력의 변화
- 현재 D3는 ajv로 *Purpose별 표준 섹션*을 강제. Hybrid에서도 같은 강제력 가능:
  - **Frontmatter** → 기존 JSON 스키마(slim 버전)로 그대로 검증.
  - **본문 섹션** → 정규식 + AST 파서로 "각 Purpose의 필수 H2 헤더가 존재하고 비어있지 않은지" 검증.
- 즉, **강제력 자체는 줄지 않는다**. 검증 코드만 조금 늘어남.

### 3.4 LLM 출력 신뢰성
- 실험적 사실: LLM은 *긴 자연어가 들어간 JSON*에서 escape 실수가 잦다(따옴표, 백슬래시, 줄바꿈). Wave 2~v0.3에서 이게 실패 모드의 큰 비중을 차지할 가능성.
- Markdown 본문은 LLM의 native 출력 패턴이라 *failed WD 발생률이 낮다*.

### 3.5 도구·생태계
- Markdown은 Mermaid, 코드블록, 표, 인라인 LaTeX, 이미지 임베드를 그대로 사용 가능. JSON에서는 모두 별도 ArtifactRef로 분리해야 함.
- 반면 *프로그램이 필드를 읽기*는 JSON이 압도적. Hybrid는 frontmatter 부분만 프로그램 접근, 본문은 텍스트 접근.

---

## 4. 위험·완화

| 위험 (Hybrid 채택 시) | 완화책 |
|---|---|
| Hash 결정성 | "canonical form" 명시 — (1) frontmatter는 YAML 키 알파벳 정렬 후 직렬화, (2) 본문은 라인 끝 LF 통일·trailing whitespace 제거·연속 공백 1개로 정규화. 이 결과를 SHA-256. |
| 섹션 검증 깨짐 | H2 헤더 이름은 *정확 일치*(case-sensitive)로 강제. 검증 파서가 missing/오타를 잡고 ajv처럼 'failed'로 발행 거부. 음성 케이스 3건 동등 보장. |
| Lineage·메타 누락 | frontmatter 스키마가 기존 JSON 스키마의 메타 부분과 1:1이라 *동등한 ajv 검증* 유지. |
| 어댑터 변환 비용 | 작은 파서 한 번 만들면 두 어댑터(LangGraph/CrewAI)가 공유. 라이브러리 활용 가능(`gray-matter`, `markdown-it`, `python-frontmatter`). |
| Extras 표현 | Extras는 frontmatter의 `extras:` 블록 또는 본문 끝의 `## Extras` 섹션에 YAML fenced block으로 — D3와 의미 동일. |
| 검증 비용 | ajv 한 번 → ajv(frontmatter) + 헤더 정규식. 미미. |

---

## 5. 권고

### ✅ **Hybrid (C) 채택 권고**.

**이유 (한 문장)**: 메타데이터 강제력은 그대로 유지하면서, *본문이 곧 deliverable*이 되어 변환 낭비가 사라지고, LLM 출력 신뢰성이 올라가며, 다음 Agent의 입력으로도 자연스럽다.

**구체적 형태**:
- 파일 확장자: `.wd.md` (= "Work Document Markdown")
- Frontmatter: YAML, *모든 메타·구조화 데이터 (producer, inputs, sources, defects, results 등)* 포함
- 본문: H1 (title) → blockquote (summary) → H2 표준 섹션들
- 검증: `wd_v1_md.schema.json`(frontmatter) + 섹션 헤더 정규식 + Purpose별 필수 H2 목록

### 영향
1. **D3 산출 갱신**: `wd_v1.schema.json`을 *frontmatter 전용 슬림 버전*으로 재편 + 본문 검증 룰 추가. 예제 7건 + 음성 3건은 `.wd.md`로 재생산.
2. **본 설계 문서(v0.1.5)**: §10.2 ~ §10.2.2를 hybrid 기준으로 갱신. Decision Log에 D-010 신규 추가("WD 포맷 = Frontmatter+Markdown 하이브리드").
3. **D6 SQLite**: WD 컬럼 둘로 분리 — `frontmatter_json` (인덱싱·쿼리용) + `body_md` (텍스트). hash는 canonical form 기준 그대로.
4. **D8 어댑터 명세**: WD 발행 단을 *frontmatter struct + markdown body 합성*으로 명시.

### Hybrid 거절(= JSON 유지) 합리적인 경우
- 본 시스템이 *완전 비대화형 자동화*만을 위해 쓰이고 사람이 WD를 직접 보는 일이 거의 없다면 JSON 유지 비용·이득이 합당.
- 또는 외부 시스템 통합이 *JSON-only API* 만을 가정한다면 JSON이 자연스러움. (이 경우에도 *export 시* JSON으로 변환은 trivial.)

본 프로젝트는 사람이 산출물을 직접 보는 사용 사례(부록 A의 보고서, 설계 문서 등)가 핵심이라 hybrid의 이득이 크다.

---

## 6. 즉시 의사결정 옵션

| 선택 | 이후 작업 |
|---|---|
| **(a) Hybrid 채택** *(권고)* | D3 산출을 `.wd.md`로 재작성·재검증 (반나절 작업). 본 설계 문서 §10 갱신. 그 후 Wave 2 진입. |
| (b) JSON 유지 | Wave 2 그대로 진입. 단, v0.3 PoC에서 *failed WD 발생률*과 *사람 가독성 불만*이 지표화되면 그때 다시 재검토. |
| (c) JSON + Markdown 듀얼 산출 | 가장 안전하지만 *두 산출의 동기화 비용*이 누적. 권고하지 않음. |

추천: **(a) Hybrid**. 변경 비용이 가장 낮은 지금이 가장 좋은 시점.

*결정 부탁드립니다.*
