-- D6 v0.2 / Lineage 6 테이블 (3 노드 + 3 엣지)
-- 모든 실행의 생산-소비 그래프. append-only.
-- WD 컬럼은 D-010 Hybrid 결정에 따라 frontmatter_json + body_md 분리.

PRAGMA foreign_keys = ON;

-- ─────────────────────────────────────────────
-- 노드 1) agent_instance — Role의 *실행 인스턴스*
--   같은 role_id에 instance_id가 여러 개 있을 수 있음 (병렬 처리, §10.4)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agent_instance (
  instance_id TEXT PRIMARY KEY,              -- ULID
  role_id     TEXT NOT NULL,                 -- 논리 Role 식별자
  team_id     TEXT NOT NULL,
  mission_id  TEXT,
  spawned_at  TEXT NOT NULL DEFAULT (datetime('now')),
  retired_at  TEXT
);
CREATE INDEX IF NOT EXISTS idx_ai_role    ON agent_instance(role_id);
CREATE INDEX IF NOT EXISTS idx_ai_team    ON agent_instance(team_id);
CREATE INDEX IF NOT EXISTS idx_ai_mission ON agent_instance(mission_id);

-- ─────────────────────────────────────────────
-- 노드 2) task_run — Task의 *한 번의 실행*
--   같은 task_id의 재실행은 새 run_id로 추가됨 (append-only, §10.6)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS task_run (
  run_id      TEXT PRIMARY KEY,              -- ULID
  task_id     TEXT NOT NULL,                 -- 논리 Task 식별자 (동일 task의 재실행은 같은 task_id, 다른 run_id)
  team_id     TEXT NOT NULL,
  mission_id  TEXT,
  status      TEXT NOT NULL
              CHECK (status IN ('running','success','failed','cancelled')),
  started_at  TEXT NOT NULL,
  ended_at    TEXT,
  error       TEXT,
  tokens_used INTEGER NOT NULL DEFAULT 0,
  tool_calls  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_tr_task   ON task_run(task_id);
CREATE INDEX IF NOT EXISTS idx_tr_status ON task_run(status);
CREATE INDEX IF NOT EXISTS idx_tr_team   ON task_run(team_id);

-- ─────────────────────────────────────────────
-- 노드 3) work_document — WD 버전 단위
--   (doc_id, version) 복합 unique.
--   D-010 Hybrid 결정 반영: frontmatter_json (인덱싱/쿼리) + body_md (텍스트).
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS work_document (
  wd_uid           TEXT PRIMARY KEY,         -- ULID
  doc_id           TEXT NOT NULL,            -- 안정 식별자
  version          INTEGER NOT NULL CHECK (version >= 1),
  status           TEXT NOT NULL
                   CHECK (status IN ('draft','final','superseded','failed')),
  purpose          TEXT NOT NULL
                   CHECK (purpose IN ('research','analysis','planning','design',
                                      'development','testing','delivery','custom')),
  team_id          TEXT NOT NULL,
  role_id          TEXT NOT NULL,
  task_id          TEXT NOT NULL,            -- 생산한 task의 논리 id
  produced_by_run  TEXT NOT NULL,            -- 어느 run이 발행했나
  frontmatter_json TEXT NOT NULL,            -- canonical frontmatter (JSON)
  body_md          TEXT NOT NULL,            -- canonical markdown body
  hash             TEXT NOT NULL,            -- 64-char hex sha256
  rules_applied_json TEXT NOT NULL DEFAULT '[]',
  schema_ref       TEXT,
  created_at       TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at       TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (doc_id, version),
  FOREIGN KEY (produced_by_run) REFERENCES task_run(run_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_wd_doc_id   ON work_document(doc_id);
CREATE INDEX IF NOT EXISTS idx_wd_hash     ON work_document(hash);
CREATE INDEX IF NOT EXISTS idx_wd_status   ON work_document(status);
CREATE INDEX IF NOT EXISTS idx_wd_purpose  ON work_document(purpose);
CREATE INDEX IF NOT EXISTS idx_wd_team     ON work_document(team_id);

-- ─────────────────────────────────────────────
-- 엣지 1) edge_performed_by  TaskRun → AgentInstance
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS edge_performed_by (
  run_id      TEXT NOT NULL,
  instance_id TEXT NOT NULL,
  recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (run_id, instance_id),
  FOREIGN KEY (run_id) REFERENCES task_run(run_id) ON DELETE CASCADE,
  FOREIGN KEY (instance_id) REFERENCES agent_instance(instance_id) ON DELETE CASCADE
);

-- ─────────────────────────────────────────────
-- 엣지 2) edge_produced  TaskRun → WorkDocument
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS edge_produced (
  run_id      TEXT NOT NULL,
  wd_uid      TEXT NOT NULL,
  recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (run_id, wd_uid),
  FOREIGN KEY (run_id) REFERENCES task_run(run_id) ON DELETE CASCADE,
  FOREIGN KEY (wd_uid) REFERENCES work_document(wd_uid) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ep_wd  ON edge_produced(wd_uid);

-- ─────────────────────────────────────────────
-- 엣지 3) edge_consumed  TaskRun ← WorkDocument (이 WD를 입력으로 본 run)
-- ─────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS edge_consumed (
  run_id      TEXT NOT NULL,
  wd_uid      TEXT NOT NULL,
  recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
  PRIMARY KEY (run_id, wd_uid),
  FOREIGN KEY (run_id) REFERENCES task_run(run_id) ON DELETE CASCADE,
  FOREIGN KEY (wd_uid) REFERENCES work_document(wd_uid) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ec_wd  ON edge_consumed(wd_uid);
CREATE INDEX IF NOT EXISTS idx_ec_run ON edge_consumed(run_id);
