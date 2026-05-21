# GitHub 업로드 가이드

> 본 폴더(`D:\dev\work\flow-agents\작업을 위한 Agent 팀 만들기`)를 GitHub repo `auto-agent-team-mvp`에 올리는 가이드.

## 사전 확인

- 본인 PC에서 `git --version` 동작 확인
- GitHub 계정 자격증명이 git에 설정되어 있는지 확인 (`git config --global user.name`, `git config --global user.email`)
- D:\dev\work\easy-law 가 정상 push되고 있으므로 자격증명은 OK일 가능성 높음

## 1단계 — 잔재 정리 (한 번만)

샌드박스에서 git init을 시도한 잔재가 남아 있을 수 있습니다.

**PowerShell**:
```powershell
cd "D:\dev\work\flow-agents\작업을 위한 Agent 팀 만들기"
if (Test-Path .git) { Remove-Item -Recurse -Force .git }
```

**Git Bash**:
```bash
cd "/d/dev/work/flow-agents/작업을 위한 Agent 팀 만들기"
rm -rf .git
```

## 2단계 — 로컬 git 저장소 초기화

```bash
cd "D:\dev\work\flow-agents\작업을 위한 Agent 팀 만들기"
git init -b main
git add .
git status            # .gitignore 가 잘 적용되어 *.db 등 제외되는지 확인
git commit -m "Initial commit — v1.0 운영 진입"
```

## 3단계 — GitHub에 repo 생성

웹에서 https://github.com/new 접속해서:
- Repository name: `auto-agent-team-mvp`
- Description: `자연어 명세 → harness 기반 Agent 팀 자동 구성·실행 시스템`
- Visibility: Private 또는 Public (본인 선택)
- ⚠️ **"Initialize this repository with a README" 등 체크 옵션은 모두 OFF** (충돌 방지)

생성 후 URL은 `https://github.com/ggongsu/auto-agent-team-mvp` 형태일 것입니다.

## 4단계 — 원격 추가 후 push

```bash
git remote add origin https://github.com/ggongsu/auto-agent-team-mvp.git
git push -u origin main
```

또는 SSH (easy-law가 SSH 쓰면 동일):
```bash
git remote add origin git@github.com:ggongsu/auto-agent-team-mvp.git
git push -u origin main
```

## 5단계 — 확인

GitHub에서 repo 페이지 새로고침 → README.md 가 자동 렌더링되어 보여야 합니다.

## 후속 — 변경사항 push

이후 작업 시:
```bash
git add .
git commit -m "v1.1 — CrewAI 실 통합"
git push
```

## 트러블슈팅

| 증상 | 해결 |
|---|---|
| `fatal: bad config line` | `rm -rf .git && git init -b main` 다시 |
| 파일 한글 이름이 깨짐 | `git config core.quotepath false` |
| 큰 binary 파일 경고 | `.gitignore`에 추가 후 `git rm --cached <파일>` |
| Permission denied (publickey) | SSH 키 설정 또는 HTTPS URL 사용 |

## 참고

- 폴더 한글 이름 (`작업을 위한 Agent 팀 만들기`)이 repo 이름과 다른 건 정상.
  Repo는 `auto-agent-team-mvp`로, 로컬 폴더 이름은 그대로 유지됨.
- 본 파일 자체도 commit에 포함됩니다 (push 후에 README와 함께 보임).
