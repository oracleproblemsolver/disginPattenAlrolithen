"""가속 아키텍처 검증: 조합 222개 × (v3 훅 / 특수화 / 특수화+일괄) — 결과 일치와 시간 → 판정.db 가속검증

실행: python test_가속.py
"""
import itertools
import json
import os
import sqlite3
import statistics
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 가속  # noqa: E402
from 조합 import v3조합 as V  # noqa: E402
from test_조합 import 기능, 같음, 작업목록  # noqa: E402


def 세션(기능들, 방식, 차갑게=True):
    if 차갑게:
        V.캐시비우기()
    if 방식 == "훅":
        return V.실행(기능들, 작업목록)
    if 방식 == "특수화":
        return V.실행(기능들, 작업목록, 변환=가속.특수화)
    return V.실행(기능들, 작업목록, 변환=가속.특수화, 일괄=True)


def 시간(기능들, 방식, 차갑게):
    값 = []
    세션(기능들, 방식, 차갑게)                               # 조합 생성(특수화)은 한 번 미리
    for _ in range(5):
        t = time.perf_counter()
        세션(기능들, 방식, 차갑게)
        값.append((time.perf_counter() - t) * 1e3)
    return statistics.median(값)


def 하나(기능들):
    warnings.filterwarnings("ignore")
    기능들 = list(기능들)
    이름 = "+".join(기능들)
    if V.충돌(기능들):
        return 이름, None
    기준 = 세션(기능들, "훅")
    결과 = {}
    for 방식 in ("특수화", "특수화+일괄"):
        r = 세션(기능들, 방식)
        결과[방식 + "_일치"] = all(같음(a, b) for a, b in zip(r, 기준))
    결과["일괄적용"] = 가속.일괄가능(V.만들기(기능들, 가속.특수화)[0])
    결과["ms"] = {m: round(시간(기능들, m, True), 3) for m in ("훅", "특수화", "특수화+일괄")}
    결과["ms_캐시적중"] = {m: round(시간(기능들, m, False), 3) for m in ("훅", "특수화", "특수화+일괄")}
    return 이름, 결과


def main():
    조합들 = [c for k in (1, 2, 3) for c in itertools.combinations(기능, k)] + [tuple(f for f in 기능 if f != "소수")]
    with ProcessPoolExecutor() as 풀:
        결과 = {k: v for k, v in 풀.map(하나, 조합들, chunksize=4) if v is not None}
    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 가속검증 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 가속검증")
    db.executemany("INSERT INTO 가속검증 VALUES (?, ?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in 결과.items()])
    db.commit()
    요약 = {}
    for 방식 in ("특수화", "특수화+일괄"):
        일치 = sum(v[방식 + "_일치"] for v in 결과.values())
        for 열 in ("ms", "ms_캐시적중"):
            배율 = [v[열]["훅"] / v[열][방식] for v in 결과.values()]
            요약[f"{방식}.{열}"] = {"일치": f"{일치}/{len(결과)}", "중앙": round(statistics.median(배율), 2),
                                 "최소": round(min(배율), 2), "최대": round(max(배율), 2),
                                 "빨라진_비율": round(sum(b > 1 for b in 배율) / len(배율), 3)}
            print(f"{방식:8s} {열:10s} 일치 {일치}/{len(결과)}  훅 대비 {statistics.median(배율):.2f}배 "
                  f"(최소 {min(배율):.2f}, 최대 {max(배율):.2f}, 빨라진 조합 {sum(b > 1 for b in 배율)}/{len(배율)})")
    with open(os.path.join(여기, "가속_요약.json"), "w") as f:
        json.dump(요약, f, ensure_ascii=False, indent=1)
    적용 = [v for v in 결과.values() if v["일괄적용"]]
    for 열 in ("ms", "ms_캐시적중"):
        배율 = [v[열]["훅"] / v[열]["특수화+일괄"] for v in 적용]
        요약[f"일괄적용조합.{열}"] = {"조합수": len(적용), "중앙": round(statistics.median(배율), 2),
                                  "최소": round(min(배율), 2), "최대": round(max(배율), 2)}
        print(f"일괄 적용 조합 {len(적용)}/{len(결과)} {열}: 훅 대비 중앙 {statistics.median(배율):.2f}배 (최소 {min(배율):.2f}, 최대 {max(배율):.2f})")
    with open(os.path.join(여기, "가속_요약.json"), "w") as f:
        json.dump(요약, f, ensure_ascii=False, indent=1)
    불일치 = [k for k, v in 결과.items() if not (v["특수화_일치"] and v["특수화+일괄_일치"])]
    print("불일치:", 불일치[:10])
    return not 불일치


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
