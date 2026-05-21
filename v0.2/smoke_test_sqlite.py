"""
D6 DoD 검증 — 인메모리 SQLite 스모크 테스트.

검증 항목:
  (a) DDL 적재 (library 7 + lineage 6 테이블)
  (b) WD insert / 조회
  (c) TaskRun + PERFORMED_BY / PRODUCED / CONSUMED 엣지 추가
  (d) "최종 WD의 조상 모두 찾기" recursive CTE 쿼리

실행:
  python3 smoke_test_sqlite.py
"""
import sqlite3
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # ─── (a) DDL 적재
    for fn in ("schema_library.sql", "schema_lineage.sql"):
        with open(os.path.join(HERE, fn), encoding="utf-8") as f:
            cur.executescript(f.read())

    # 테이블 13개 존재 확인
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [r["name"] for r in cur.fetchall()]
    expected = [
        # Library 7
        "capability", "capability_purpose_eligibility", "capability_skill_map",
        "judge_role", "team_template", "team_template_eval", "team_template_tag",
        # Lineage 6
        "agent_instance", "edge_consumed", "edge_performed_by", "edge_produced",
        "task_run", "work_document",
    ]
    missing = set(expected) - set(tables)
    extra = set(tables) - set(expected)
    print(f"(a) 테이블 적재 — 생성된 {len(tables)}개, 기대 {len(expected)}개")
    if missing:
        print(f"  ❌ 누락: {sorted(missing)}")
        return 1
    if extra:
        print(f"  ⚠️ 예상 외 테이블: {sorted(extra)}")
    print("  ✅ 13/13 테이블 적재")

    # ─── (b) WD insert / 조회 — 부록 A의 research/analysis/planning 3건
    # TaskRun 부터 추가 (FK 충족)
    runs = [
        ("run_a4", "task_a4", "team_research", "m1"),
        ("run_b1", "task_b1", "team_analysis", "m1"),
        ("run_c2", "task_c2", "team_planning", "m1"),
    ]
    for run_id, task_id, team_id, mission in runs:
        cur.execute(
            "INSERT INTO task_run(run_id, task_id, team_id, mission_id, status, started_at, ended_at) "
            "VALUES (?, ?, ?, ?, 'success', datetime('now', '-2 hours'), datetime('now', '-1 hours'))",
            (run_id, task_id, team_id, mission),
        )

    # AgentInstance 3개
    agents = [
        ("ai_researcher_01", "researcher_01", "team_research", "m1"),
        ("ai_market_analyst", "market_analyst", "team_analysis", "m1"),
        ("ai_strategist", "strategist", "team_planning", "m1"),
    ]
    for instance_id, role_id, team_id, mission in agents:
        cur.execute(
            "INSERT INTO agent_instance(instance_id, role_id, team_id, mission_id) VALUES (?, ?, ?, ?)",
            (instance_id, role_id, team_id, mission),
        )

    # PERFORMED_BY 엣지
    for run_id, instance_id in [
        ("run_a4", "ai_researcher_01"),
        ("run_b1", "ai_market_analyst"),
        ("run_c2", "ai_strategist"),
    ]:
        cur.execute(
            "INSERT INTO edge_performed_by(run_id, instance_id) VALUES (?, ?)",
            (run_id, instance_id),
        )

    # WD 3건 — frontmatter_json + body_md 분리 (D-010)
    wds = [
        ("wd_research_v1", "research_pack_sea_payment", 1, "final", "research",
         "team_research", "researcher_01", "task_a4", "run_a4",
         {"purpose": "research", "sources": [{"title": "X", "url": "https://x"}]},
         "# 제목\n\n> 요약\n\n## Scope\n\n범위.\n\n## Methodology\n\n방법.\n\n## Findings\n\n- f1\n\n## Gaps\n\n- g1\n",
         "a" * 64),
        ("wd_analysis_v1", "analysis_report_sea_payment", 1, "final", "analysis",
         "team_analysis", "market_analyst", "task_b1", "run_b1",
         {"purpose": "analysis"},
         "# 분석\n\n> 요약\n\n## Data Summary\n\n...\n\n## Methods\n\n...\n\n## Insights\n\n- i1\n\n## Caveats\n\n- c1\n",
         "b" * 64),
        ("wd_planning_v2", "entry_strategy_sea_payment", 2, "final", "planning",
         "team_planning", "strategist", "task_c2", "run_c2",
         {"purpose": "planning", "options": [], "risks": []},
         "# 권고\n\n> 요약\n\n## Goals\n\n- g1\n\n## Recommendation\n\n권고.\n",
         "c" * 64),
    ]
    for w in wds:
        cur.execute(
            "INSERT INTO work_document(wd_uid, doc_id, version, status, purpose, team_id, role_id, task_id, "
            "produced_by_run, frontmatter_json, body_md, hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8],
             json.dumps(w[9], ensure_ascii=False), w[10], w[11]),
        )

    # 조회 — wd_research_v1
    cur.execute("SELECT doc_id, version, status, purpose FROM work_document WHERE wd_uid = ?", ("wd_research_v1",))
    row = cur.fetchone()
    assert row is not None and row["doc_id"] == "research_pack_sea_payment", "WD 조회 실패"
    print(f"(b) WD insert/조회 — {row['doc_id']} v{row['version']} ({row['status']}, {row['purpose']})  ✅")

    # ─── (c) PRODUCED / CONSUMED 엣지 추가
    cur.execute("INSERT INTO edge_produced(run_id, wd_uid) VALUES (?, ?)", ("run_a4", "wd_research_v1"))
    cur.execute("INSERT INTO edge_produced(run_id, wd_uid) VALUES (?, ?)", ("run_b1", "wd_analysis_v1"))
    cur.execute("INSERT INTO edge_produced(run_id, wd_uid) VALUES (?, ?)", ("run_c2", "wd_planning_v2"))

    # research → analysis (b1이 research를 입력으로)
    cur.execute("INSERT INTO edge_consumed(run_id, wd_uid) VALUES (?, ?)", ("run_b1", "wd_research_v1"))
    # analysis → planning (c2가 analysis를 입력으로)
    cur.execute("INSERT INTO edge_consumed(run_id, wd_uid) VALUES (?, ?)", ("run_c2", "wd_analysis_v1"))

    # 엣지 개수 확인
    cur.execute("SELECT COUNT(*) FROM edge_performed_by")
    eb = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM edge_produced")
    ep = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM edge_consumed")
    ec = cur.fetchone()[0]
    print(f"(c) 엣지 추가 — PERFORMED_BY={eb}, PRODUCED={ep}, CONSUMED={ec}  ✅")
    assert eb == 3 and ep == 3 and ec == 2

    # ─── (d) 조상 CTE — 최종 WD(wd_planning_v2)까지 *기여한 모든 조상 WD*
    cte = """
    WITH RECURSIVE ancestors(wd_uid, depth, path) AS (
        SELECT wd_uid, 0, wd_uid FROM work_document WHERE wd_uid = :start
        UNION ALL
        SELECT ec.wd_uid, a.depth + 1, a.path || ' <- ' || ec.wd_uid
        FROM ancestors a
        JOIN edge_produced ep   ON ep.wd_uid = a.wd_uid              -- a를 발행한 run
        JOIN edge_consumed ec   ON ec.run_id = ep.run_id              -- 그 run이 입력으로 본 WD
    )
    SELECT * FROM ancestors WHERE depth > 0 ORDER BY depth;
    """
    cur.execute(cte, {"start": "wd_planning_v2"})
    rows = cur.fetchall()
    print(f"(d) 조상 CTE — wd_planning_v2 의 조상 {len(rows)}건:")
    for r in rows:
        print(f"    depth={r['depth']}  wd={r['wd_uid']}")
    # 기대: wd_analysis_v1 (depth 1), wd_research_v1 (depth 2)
    ancestor_uids = {r["wd_uid"] for r in rows}
    expected_ancestors = {"wd_analysis_v1", "wd_research_v1"}
    assert ancestor_uids == expected_ancestors, f"조상 집합 불일치: {ancestor_uids}"
    print("  ✅ 기대 조상 집합 일치")

    # ─── 추가 sanity — Library 7 테이블에 capability 부트스트랩 한 건 insert
    cur.execute(
        "INSERT INTO capability(id, label, definition) VALUES (?, ?, ?)",
        ("research_web", "웹 리서치", "외부 공개 문서에서 1차 자료를 수집한다."),
    )
    cur.execute(
        "INSERT INTO capability_purpose_eligibility(capability_id, purpose, eligibility) "
        "VALUES (?, ?, ?)",
        ("research_web", "research", "allow"),
    )
    cur.execute("SELECT eligibility FROM capability_purpose_eligibility WHERE capability_id = 'research_web'")
    row = cur.fetchone()
    assert row["eligibility"] == "allow"
    print("(extra) Library — capability + eligibility insert/조회 ✅")

    print("\n결과: 모든 검증 통과 (a)(b)(c)(d) + extra. D6 DoD 충족.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
