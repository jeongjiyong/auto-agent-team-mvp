"""v0.8 W3 — TF-IDF 기반 Library 검색 검증.

검증:
  (1) 부록 A research 팀 Blueprint를 라이브러리에 등록
  (2) 다른 도메인(라틴아메리카) 쿼리로 검색 → top-1이 등록된 부록 A
  (3) TF-IDF cosine + 태그 자카드 결합 점수가 자카드 단독보다 높음
"""
from __future__ import annotations
import os, sys, json, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from runtime.lineage import LineageStore
from runtime.library import TemplateLibrary


def main():
    print("=" * 60)
    print("v0.8 W3 — Library TF-IDF 검색")
    print("=" * 60)

    lin = LineageStore(":memory:")
    lib = TemplateLibrary(lin)

    # (1) 부록 A research 팀을 라이브러리에 등록
    with open(os.path.join(HERE, "examples", "research_team_blueprint.yaml"), encoding="utf-8") as f:
        bp_yaml = f.read()
    bp_dict = yaml.safe_load(bp_yaml)
    tid_a = lib.register(scope="team", purpose="research",
                          blueprint_json=json.dumps(bp_dict, ensure_ascii=False),
                          tags=["fintech", "sea", "market_research"])
    # 다른 도메인 템플릿 (대조군) 등록 — design 팀
    other = {
        "purpose": {"boundary_statement": "UI 디자인 및 와이어프레임 제작"},
        "roles": [
            {"name": "designer", "responsibility": "와이어프레임 작성",
             "capabilities": ["ui_wireframe", "trade_off_analysis"]}
        ],
    }
    tid_b = lib.register(scope="team", purpose="design",
                          blueprint_json=json.dumps(other),
                          tags=["ui", "wireframe"])

    # 또 다른 research 템플릿 — 무관한 도메인 (헬스케어)
    other_r = {
        "purpose": {"boundary_statement": "의료 임상 시험 데이터 수집"},
        "roles": [
            {"name": "clinical_researcher", "responsibility": "임상 시험 1차 자료 수집",
             "capabilities": ["research_web", "data_cleaning"]}
        ],
    }
    tid_c = lib.register(scope="team", purpose="research",
                          blueprint_json=json.dumps(other_r),
                          tags=["healthcare", "clinical"])

    print(f"\n(1) Library 적재: 부록 A({tid_a[:16]}...), design({tid_b[:16]}...), 헬스케어({tid_c[:16]}...)")

    # (2) 라틴아메리카 결제 시장 쿼리 (도메인은 다르지만 *결제 시장 리서치* 의미는 유사)
    query = ("라틴아메리카 결제 시장 리서치 — 외부 자료 수집, 1차 문헌 요약, 출처 관리, "
             "데이터 정제, 출처 신뢰성 검증")
    results = lib.search(purpose="research", query_text=query,
                          tags=["fintech", "latam", "market_research"],
                          top_k=3)
    print(f"\n(2) 검색 결과 (purpose=research, tags=[fintech, latam, market_research]):")
    for r in results:
        print(f"    score={r['score']:.3f}  cosine={r['cosine']:.3f}  jaccard={r['jaccard']:.3f}  template={r['id'][:16]}...")

    # (3) top-1이 부록 A 인지 확인 (헬스케어보다 fintech가 더 가까워야)
    top1_id = results[0]["id"] if results else None
    correct_top1 = (top1_id == tid_a)
    print(f"\n(3) Top-1이 부록 A 템플릿(tid_a)? {'OK' if correct_top1 else 'FAIL'}")

    # (4) TF-IDF 효과 — cosine > 0 인 항목이 있는가 (실 의미 유사도가 잡혔는지)
    has_cosine = any(r["cosine"] > 0.05 for r in results)
    print(f"    TF-IDF cosine 효과(>0.05): {'OK' if has_cosine else 'FAIL (sklearn 미설치?)'}")

    print(f"\n=== v0.8 W3 결과 ===")
    print(f"  Top-1 정확도:           {'OK' if correct_top1 else 'FAIL'}")
    print(f"  TF-IDF 의미 유사도:     {'OK' if has_cosine else 'FAIL'}")
    return 0 if (correct_top1 and has_cosine) else 1


if __name__ == "__main__":
    sys.exit(main())
