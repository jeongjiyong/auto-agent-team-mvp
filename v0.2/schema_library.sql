-- D6 v0.2 / Library 7 테이블
-- Team Template 재사용 + 코어 ontology + Judge 카탈로그 저장.
-- SQLite 3.38+ (JSON1 함수 사용).

PRAGMA foreign_keys = ON;

-- ─────────────────────────────────────────────
-- 1) capability — 코어 30개 ontology
--    (core_capabilities.yaml의 권위 사본을 부트스트랩 시 적재)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS capability (
  id            TEXT PRIMARY KEY,            -- "research_web"
  label         TEXT NOT NULL,
  definition    TEXT NOT NULL,
  examples_json TEXT NOT NULL DEFAULT '[]',
  typical_tools_json TEXT NOT NULL DEFAULT '[]',
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ─────────────────────────────────────────────
-- 2) capability_skill_map — capability ↔ Skills 다대다
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS capability_skill_map (
  capability_id TEXT NOT NULL,
  skill_name    TEXT NOT NULL,
  status        TEXT NOT NULL DEFAULT 'mapped'
                CHECK (status IN ('mapped','partial','candidate_queue')),
  notes         TEXT,
  last_verified TEXT NOT NULL DEFAULT (date('now')),
  PRIMARY KEY (capability_id, skill_name),
  FOREIGN KEY (capability_id) REFERENCES capability(id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- 3) capability_purpose_eligibility — 30×7 매트릭스
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS capability_purpose_eligibility (
  capability_id TEXT NOT NULL,
  purpose       TEXT NOT NULL
                CHECK (purpose IN ('research','analysis','planning','design',
                                   'development','testing','delivery')),
  eligibility   TEXT NOT NULL
                CHECK (eligibility IN ('allow','warn','deny')),
  note          TEXT,
  PRIMARY KEY (capability_id, purpose),
  FOREIGN KEY (capability_id) REFERENCES capability(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_cpe_purpose_elig
  ON capability_purpose_eligibility(purpose, eligibility);

-- ─────────────────────────────────────────────
-- 4) judge_role — Judge Role 카탈로그
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS judge_role (
  id             TEXT PRIMARY KEY,           -- "quality_judge"
  name           TEXT NOT NULL,
  responsibility TEXT NOT NULL,
  definition_json TEXT NOT NULL,             -- judge_roles.yaml의 한 항목 전체 JSON
  created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ─────────────────────────────────────────────
-- 5) team_template — 재사용 가능한 Team/Mission Blueprint
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS team_template (
  id             TEXT PRIMARY KEY,           -- ULID 또는 hash
  scope          TEXT NOT NULL
                 CHECK (scope IN ('team','mission')),
  purpose        TEXT,                       -- single team이면 그 팀의 purpose
  blueprint_json TEXT NOT NULL,              -- TeamBlueprint 또는 Mission JSON 전체
  origin_run_id  TEXT,                       -- 어느 run에서 도출된 템플릿인가 (FK는 lineage.task_run.run_id 의미적)
  created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_tt_purpose ON team_template(purpose);
CREATE INDEX IF NOT EXISTS idx_tt_scope   ON team_template(scope);

-- ─────────────────────────────────────────────
-- 6) team_template_tag — 도메인 태그 (warm-start 검색)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS team_template_tag (
  template_id TEXT NOT NULL,
  tag         TEXT NOT NULL,
  PRIMARY KEY (template_id, tag),
  FOREIGN KEY (template_id) REFERENCES team_template(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ttt_tag ON team_template_tag(tag);

-- ─────────────────────────────────────────────
-- 7) team_template_eval — 템플릿 사용 결과
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS team_template_eval (
  id              INTEGER PRIMARY KEY AUTOINCREMENT,
  template_id     TEXT NOT NULL,
  run_id          TEXT,                      -- 어느 run의 평가인가
  quality_score   REAL,                      -- 0.0 ~ 1.0
  cost_tokens     INTEGER,
  duration_min    REAL,
  hard_violations INTEGER NOT NULL DEFAULT 0,
  soft_violations INTEGER NOT NULL DEFAULT 0,
  notes           TEXT,
  created_at      TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (template_id) REFERENCES team_template(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_tte_template ON team_template_eval(template_id);
CREATE INDEX IF NOT EXISTS idx_tte_quality  ON team_template_eval(quality_score);
