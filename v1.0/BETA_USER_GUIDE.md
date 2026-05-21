# 베타 사용자 가이드 — v1.0

> 자연어 명세를 던지면 자동으로 Agent 팀이 구성·실행되어 결과를 돌려주는 시스템.

## 1. 사전 준비 (5분)

```bash
# 1. Python 3.10+
python3 --version

# 2. 의존성 설치
pip install pyyaml jsonschema langgraph langchain-core scikit-learn

# 3. (선택) LLM 키 설정 — 둘 중 하나
export ANTHROPIC_API_KEY="sk-ant-..."
# 또는 정액제(구독) 토큰
export CLAUDE_CODE_OAUTH_TOKEN="..."
# 또는 OpenAI
export OPENAI_API_KEY="sk-..."

# 키가 없으면 자동으로 mock provider 사용 (fixture 응답)
```

## 2. 명세 작성

`spec.md` 양식:

```markdown
# 프로젝트 제목

한두 문장으로 무엇을 하려는지 요약.

## 목표
- 첫 번째 목표
- 두 번째 목표

## 산출물
- 무엇을 받고 싶은가
- 무엇이 결과로 남아야 하는가

## 제약
- 기한
- 사실 출처 명시 같은 품질 요구
```

## 3. 실행

```bash
cd v1.0
python3 cli_run.py path/to/spec.md --out-dir ./output
```

옵션:
- `--provider mock | anthropic | openai` — 명시 지정 (기본은 환경 자동 분기)
- `--mock-responses path/to/fixtures.yaml` — mock 모드에서 응답 fixture

## 4. 결과 확인

`./output/` 폴더에 다음이 생성됨:

| 파일 | 내용 |
|---|---|
| `mission_blueprint.yaml` | L3가 자동 생성한 팀 구조 |
| `lineage.db` | SQLite Lineage Graph (모든 task/WD/엣지) |
| `llm_cache.db` | LLM 응답 캐시 (재실행 비용 절감) |
| `run_report.html` | Gantt + WD 트리 + 비용 카드 |

브라우저에서 `run_report.html` 열어 확인.

## 5. 비용·예산

- **PAYG (`api_key`)**: 토큰당 청구. 비용 cap = $5/Mission (기본)
- **정액제 (`subscription`)**: cost=0 표시. 요청 수 cap = 500/Mission
- **Mock**: 비용 0, fixture 응답

Run Report 비용 카드가 billing mode에 따라 자동 전환.

## 6. 재실행 (cascade)

같은 명세를 다시 돌리면:
- 캐시 히트로 비용 절감
- WD가 같은 doc_id로 새 버전 발행
- 이전 version은 `superseded`로 보존 (Lineage에서 추적 가능)

## 7. 피드백

문제 발견 또는 개선 제안은 issue tracker에 등록. Run Report 화면에서 *비용 카드의 빨간 표시*는 cap 위반 직전 경고.

## 8. 한계 (정직한 안내)

- **LLM 비결정성**: 같은 명세를 두 번 돌리면 출력 텍스트는 다를 수 있음. 시스템 *구조* (어떤 팀이 만들어졌고 어떤 WD가 발행되었는지)는 같음.
- **L2 Closed Set**: 명세에 capability ontology에 없는 단어가 등장하면 자동 추가 안 함. L2 출력의 `open_questions`를 확인 후 직접 ontology 확장 요청.
- **CrewAI 어댑터**: v1.0은 LangGraph 실 라이브러리만 통합. CrewAI는 셈맨틱 모사 (v1.1 통합 예정).
- **벡터 검색**: sentence-transformers 미설치 시 TF-IDF로 fallback.

## 9. 트러블슈팅

| 증상 | 원인 | 해결 |
|---|---|---|
| `ANTHROPIC_API_KEY가 설정되지 않음` | 키 미설정 | `export ANTHROPIC_API_KEY=...` 또는 `--provider mock` |
| `BudgetExceeded` | cap 초과 | `cli_run.py`의 BudgetCaps 조정 |
| L2 빈 capability | 명세가 키워드를 못 잡음 | 명세에 명시적 동사 사용 ("리서치", "분석" 등) |
| WD validation 실패 | LLM 응답 형식 깨짐 | mock 모드에서 fixture 응답 확인 |
