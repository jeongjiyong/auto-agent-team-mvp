"""v0.9 W4 — L1/L2/L3 자동화 검증.

검증:
  (1) 부록 A 명세를 자연어 한 페이지로 던지면 ProjectSpec 정규화
  (2) L2가 Closed set ontology 안에서 capability 추출 (환각 없음)
  (3) L2가 3개 Purpose (research, analysis, planning) 식별
  (4) L3가 3-팀 Mission Blueprint 자동 생성
  (5) 생성된 Blueprint를 LangGraphRealAdapter로 실행 가능 (구조 검증)
"""
from __future__ import annotations
import os, sys, json, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from runtime.l1_ingestor import ingest
from runtime.l2_analyzer import analyze, load_capability_ontology
from runtime.l3_composer import compose


SAMPLE_SPEC = """# 동남아 결제 시장 진입 전략

2026 Q3 시장 진입을 위해 동남아 4개국 결제 시장 리서치를 수행하고, 그 결과를 분석한 뒤
진입 전략 기획서를 작성한다.

## 목표
- 베트남, 인도네시아, 태국, 필리핀 결제 시장 1차 자료 수집
- 시장 매력도 정량 분석 및 인사이트 도출
- VN→ID 2단계 진입 전략 권고안 작성

## 산출물
- 시장 리서치 팩 (출처 명시, 인용 검수 완료)
- 분석 리포트 (점수 행렬, 차트 포함)
- 진입 전략 기획서 (옵션 비교, 리스크 분석)

## 제약
- 2026-05-30 까지 완료
- 모든 사실은 출처 명시 필수
"""


def main():
    print("=" * 60)
    print("v0.9 W4 — L1/L2/L3 자동화 검증")
    print("=" * 60)

    # (1) L1
    spec = ingest(SAMPLE_SPEC)
    print(f"\n(1) L1 ProjectSpec:")
    print(f"    title: {spec.title}")
    print(f"    summary: {spec.summary[:80]}...")
    print(f"    goals: {len(spec.goals)}")
    print(f"    deliverables: {len(spec.deliverables)}")
    print(f"    domain_tags: {spec.domain_tags}")
    l1_ok = bool(spec.title and spec.goals and spec.deliverables)
    print(f"    OK: {l1_ok}")

    # (2) L2
    v02_dir = os.path.normpath(os.path.join(HERE, "..", "v0.2"))
    onto = load_capability_ontology(v02_dir)
    l2 = analyze(spec, v02_dir=v02_dir)
    # closed set 검증 — 모든 demand가 ontology 안에
    closed_set_ok = all(cap in onto for cap in l2.capability_demand)
    print(f"\n(2) L2 Capability demand ({len(l2.capability_demand)}건, closed set?{closed_set_ok}):")
    for cap, lvl in list(l2.capability_demand.items())[:10]:
        print(f"    · {cap}: {lvl}")

    print(f"\n(3) L2 Purposes: {l2.purposes}")
    purposes_ok = "research" in l2.purposes and "analysis" in l2.purposes and "planning" in l2.purposes

    # (4) L3
    mission = compose(l2, v02_dir=v02_dir)
    print(f"\n(4) L3 Mission '{mission['mission_id']}' — {len(mission['teams'])} 팀")
    for t in mission["teams"]:
        pu = t["purpose"]["id"]
        roles = [r["id"] for r in t["roles"]]
        n_tasks = len(t["execution_plan"]["tasks"])
        print(f"    팀 purpose={pu}, roles={roles}, tasks={n_tasks}")
    mission_ok = len(mission["teams"]) >= 3

    # (5) 구조적 호환성 — Blueprint dict가 v0.6 examples와 같은 형식인지
    sample_team = mission["teams"][0]
    required_keys = {"version", "project_ref", "purpose", "roles", "topology", "execution_plan"}
    struct_ok = required_keys.issubset(sample_team.keys())
    print(f"\n(5) 생성된 Blueprint 구조 일치: {struct_ok}")
    print(f"    keys: {sorted(sample_team.keys())}")

    # (6) Open questions
    print(f"\n(6) Open questions: {mission.get('open_questions') or '(없음)'}")

    print(f"\n=== v0.9 W4 결과 ===")
    print(f"  (1) L1 ingestor:           {'OK' if l1_ok else 'FAIL'}")
    print(f"  (2) L2 closed-set:         {'OK' if closed_set_ok else 'FAIL'}")
    print(f"  (3) L2 Purpose 식별 (>=3): {'OK' if purposes_ok else 'FAIL'}")
    print(f"  (4) L3 Mission (>=3 팀):   {'OK' if mission_ok else 'FAIL'}")
    print(f"  (5) Blueprint 구조 일치:   {'OK' if struct_ok else 'FAIL'}")
    return 0 if all([l1_ok, closed_set_ok, purposes_ok, mission_ok, struct_ok]) else 1


if __name__ == "__main__":
    sys.exit(main())
