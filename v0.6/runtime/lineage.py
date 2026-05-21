"""Lineage Graph — SQLite (Library 7 + Lineage 6 from v0.2 D6)."""
from __future__ import annotations
import os
import sqlite3
import uuid
import json
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
V02_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "v0.2"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ulid() -> str:
    return str(uuid.uuid4()).replace("-", "")[:26]


class LineageStore:
    """Append-only SQLite wrapper for Lineage Graph (and minimal Library access)."""

    def __init__(self, db_path: str = ":memory:"):
        self.con = sqlite3.connect(db_path)
        self.con.row_factory = sqlite3.Row
        self._bootstrap()

    def _bootstrap(self):
        for fn in ("schema_library.sql", "schema_lineage.sql"):
            path = os.path.join(V02_DIR, fn)
            with open(path, encoding="utf-8") as f:
                self.con.executescript(f.read())

    # ─── AgentInstance / TaskRun ────────────────────────────────────
    def spawn_agent_instance(self, role_id: str, team_id: str, mission_id: str | None = None) -> str:
        instance_id = "ai_" + ulid()
        self.con.execute(
            "INSERT INTO agent_instance(instance_id, role_id, team_id, mission_id) VALUES (?, ?, ?, ?)",
            (instance_id, role_id, team_id, mission_id),
        )
        return instance_id

    def begin_task_run(self, task_id: str, team_id: str, instance_id: str,
                       mission_id: str | None = None) -> str:
        run_id = "tr_" + ulid()
        self.con.execute(
            "INSERT INTO task_run(run_id, task_id, team_id, mission_id, status, started_at) "
            "VALUES (?, ?, ?, ?, 'running', ?)",
            (run_id, task_id, team_id, mission_id, _now()),
        )
        self.con.execute(
            "INSERT INTO edge_performed_by(run_id, instance_id) VALUES (?, ?)",
            (run_id, instance_id),
        )
        return run_id

    def end_task_run(self, run_id: str, status: str = "success",
                     error: str | None = None,
                     tokens_used: int = 0, tool_calls: int = 0) -> None:
        self.con.execute(
            "UPDATE task_run SET status=?, ended_at=?, error=?, tokens_used=?, tool_calls=? "
            "WHERE run_id=?",
            (status, _now(), error, tokens_used, tool_calls, run_id),
        )
        self.con.commit()

    # ─── WorkDocument ───────────────────────────────────────────────
    def find_max_version(self, doc_id: str) -> int:
        row = self.con.execute(
            "SELECT MAX(version) FROM work_document WHERE doc_id=?", (doc_id,)
        ).fetchone()
        return (row[0] or 0)

    def supersede_previous(self, doc_id: str) -> None:
        self.con.execute(
            "UPDATE work_document SET status='superseded', updated_at=? "
            "WHERE doc_id=? AND status='final'",
            (_now(), doc_id),
        )

    def insert_wd(self, *, doc_id: str, version: int, status: str, purpose: str,
                  team_id: str, role_id: str, task_id: str, run_id: str,
                  frontmatter_json: str, body_md: str, hash_value: str,
                  rules_applied: list[str], schema_ref: str | None = None) -> str:
        wd_uid = "wd_" + ulid()
        self.con.execute(
            "INSERT INTO work_document(wd_uid, doc_id, version, status, purpose, team_id, role_id, task_id, "
            "produced_by_run, frontmatter_json, body_md, hash, rules_applied_json, schema_ref) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (wd_uid, doc_id, version, status, purpose, team_id, role_id, task_id, run_id,
             frontmatter_json, body_md, hash_value, json.dumps(rules_applied), schema_ref),
        )
        self.con.execute(
            "INSERT INTO edge_produced(run_id, wd_uid) VALUES (?, ?)", (run_id, wd_uid)
        )
        return wd_uid

    def record_consumed(self, run_id: str, wd_uid: str) -> None:
        self.con.execute(
            "INSERT OR IGNORE INTO edge_consumed(run_id, wd_uid) VALUES (?, ?)",
            (run_id, wd_uid),
        )

    def get_wd_by_ref(self, doc_id: str, version: int) -> dict | None:
        row = self.con.execute(
            "SELECT * FROM work_document WHERE doc_id=? AND version=?",
            (doc_id, version),
        ).fetchone()
        return dict(row) if row else None

    def get_latest_final(self, doc_id: str) -> dict | None:
        row = self.con.execute(
            "SELECT * FROM work_document WHERE doc_id=? AND status='final' "
            "ORDER BY version DESC LIMIT 1",
            (doc_id,),
        ).fetchone()
        return dict(row) if row else None

    # ─── Queries (Run Report 등) ────────────────────────────────────
    def task_runs(self, mission_id: str | None = None) -> list[dict]:
        if mission_id:
            rows = self.con.execute(
                "SELECT * FROM task_run WHERE mission_id=? ORDER BY started_at", (mission_id,)
            ).fetchall()
        else:
            rows = self.con.execute("SELECT * FROM task_run ORDER BY started_at").fetchall()
        return [dict(r) for r in rows]

    def wds(self, mission_id: str | None = None) -> list[dict]:
        rows = self.con.execute(
            "SELECT wd.* FROM work_document wd "
            "JOIN task_run tr ON tr.run_id = wd.produced_by_run "
            "WHERE (? IS NULL OR tr.mission_id=?) ORDER BY wd.created_at",
            (mission_id, mission_id),
        ).fetchall()
        return [dict(r) for r in rows]

    def ancestors_of(self, wd_uid: str) -> list[dict]:
        rows = self.con.execute(
            """
            WITH RECURSIVE ancestors(wd_uid, depth) AS (
              SELECT wd_uid, 0 FROM work_document WHERE wd_uid = ?
              UNION ALL
              SELECT ec.wd_uid, a.depth + 1
              FROM ancestors a
              JOIN edge_produced ep ON ep.wd_uid = a.wd_uid
              JOIN edge_consumed ec ON ec.run_id = ep.run_id
            )
            SELECT * FROM ancestors WHERE depth > 0 ORDER BY depth
            """,
            (wd_uid,),
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.con.close()
