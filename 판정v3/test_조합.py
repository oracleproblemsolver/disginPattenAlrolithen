"""디자인 패턴 조합별 비교: v3 vs 기존 A(독립 세션) vs 기존 B(전역 캐시)

기능 11개: 관찰(옵저버) 기록(데코레이터) 녹화(커맨드) 최빈(전략) 해석(인터프리터) 소수(템플릿 훅)
           합성(컴포지트) 상태(상태) 완화(책임 연쇄) 프록시(프록시) 작업자풀(동시성)
조합: 1개 11 + 2개 55 + 3개 165 + 전체(충돌 제외 10개) 1 = 232

작업 한 세션 = 판정 200회 (확률 10가지 반복, 20회마다 기각 1회). 세션마다 캐시를 비우고 시작한다.
측정: 시간(3회 중앙값), 메모리 최대, raise 수, 결과 일치(기존 B 순차 실행 기준), 재현성(5회), 칸 충돌

실행: python test_조합.py   → 판정.db 조합검증 테이블, 조합_요약.json
"""
import itertools
import json
import os
import sqlite3
import statistics
import sys
import time
import tracemalloc
import warnings
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

from 조합 import v3조합 as V  # noqa: E402
from 조합 import 기존조합 as K  # noqa: E402

기능 = ["관찰", "기록", "녹화", "최빈", "해석", "소수", "합성", "상태", "완화", "프록시", "작업자풀"]
_P = [0.1 * i for i in range(1, 10)] + [0.95]
작업목록 = [(2j, 10, 1.0, 10) if i % 20 == 19 else (2j, 2000, _P[i % 10], 6 if i % 2 else 7) for i in range(200)]


def 같음(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 1e-9
    # 기각끼리는 기준·길이로 비교 (v3는 더 구체적인 하위 타입을 돌려줄 수 있음)
    return (not isinstance(a, float) and not isinstance(b, float)
            and (getattr(a, "기준", None), getattr(a, "길이", None)) == (getattr(b, "기준", None), getattr(b, "길이", None)))


def 전부같음(xs, ys):
    return all(같음(x, y) for x, y in zip(xs, ys))


def 세션(종류, 기능들):
    if 종류 == "v3":
        V.캐시비우기()
        return V.실행(기능들, 작업목록)
    return K.실행(기능들, 작업목록, 전역캐시=(종류 == "B"))


def 시간(종류, 기능들):
    값 = []
    for _ in range(3):
        t = time.perf_counter()
        세션(종류, 기능들)
        값.append((time.perf_counter() - t) * 1e3)
    return round(statistics.median(값), 2)


def 메모리(종류, 기능들):
    tracemalloc.start()
    세션(종류, 기능들)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return round(peak / 1024, 1)


def raise수(종류, 기능들):
    M, n = sys.monitoring, [0]
    M.use_tool_id(5, "세기")
    M.register_callback(5, M.events.RAISE, lambda *a: n.__setitem__(0, n[0] + 1))
    M.set_events(5, M.events.RAISE)
    세션(종류, 기능들)
    M.set_events(5, 0)
    M.free_tool_id(5)
    return n[0]


def 하나(기능들):
    warnings.filterwarnings("ignore")
    기능들 = list(기능들)
    이름 = "+".join(기능들)
    충돌 = V.충돌(기능들)
    if 충돌:
        return 이름, {"크기": len(기능들), "충돌": 충돌}
    기준결과 = K.실행([f for f in 기능들 if f != "작업자풀"], 작업목록, 전역캐시=True)   # 순차 기준
    v3결과 = 세션("v3", 기능들)
    재현 = {k: len({json.dumps([repr(x) for x in 세션(k, 기능들)]) for _ in range(5)}) for k in ("v3", "A")}
    값 = {"크기": len(기능들), "충돌": None,
         "ms": {k: 시간(k, 기능들) for k in ("v3", "A", "B")},
         "KB": {k: 메모리(k, 기능들) for k in ("v3", "A", "B")},
         "raise": {k: raise수(k, 기능들) for k in ("v3", "A")},
         "v3_일치": 전부같음(v3결과, 기준결과),
         "기존A_일치": 전부같음(세션("A", 기능들), 기준결과),
         "서로다른결과_5회": 재현,
         "pid": os.getpid()}
    return 이름, 값


def 요약(결과):
    by = {}
    for k, v in 결과.items():
        if v["충돌"]:
            continue
        묶음 = "전체" if v["크기"] >= 10 else f"{v['크기']}개"
        by.setdefault(묶음, []).append(v)
    표 = {}
    for 묶음, vs in by.items():
        r = lambda a, b: round(statistics.median(x["ms"][a] / x["ms"][b] for x in vs), 2)  # noqa: E731
        m = lambda a, b: round(statistics.median(x["KB"][a] / x["KB"][b] for x in vs), 2)  # noqa: E731
        표[묶음] = {
            "조합수": len(vs),
            "시간_A÷v3": r("A", "v3"), "시간_B÷v3": r("B", "v3"),
            "v3가_A보다_빠른_비율": round(sum(x["ms"]["v3"] < x["ms"]["A"] for x in vs) / len(vs), 3),
            "v3가_B보다_빠른_비율": round(sum(x["ms"]["v3"] < x["ms"]["B"] for x in vs) / len(vs), 3),
            "메모리_A÷v3": m("A", "v3"), "메모리_B÷v3": m("B", "v3"),
            "v3_결과일치": f"{sum(x['v3_일치'] for x in vs)}/{len(vs)}",
            "기존A_결과일치": f"{sum(x['기존A_일치'] for x in vs)}/{len(vs)}",
            "v3_재현실패": sum(x["서로다른결과_5회"]["v3"] > 1 for x in vs),
            "기존A_재현실패": sum(x["서로다른결과_5회"]["A"] > 1 for x in vs),
            "raise_v3_중앙": statistics.median(x["raise"]["v3"] for x in vs),
            "raise_A_중앙": statistics.median(x["raise"]["A"] for x in vs),
        }
    return 표


def main():
    조합들 = [c for k in (1, 2, 3) for c in itertools.combinations(기능, k)]
    조합들.append(tuple(f for f in 기능 if f != "소수"))
    t = time.perf_counter()
    with ProcessPoolExecutor() as 풀:
        결과 = dict(풀.map(하나, 조합들, chunksize=4))
    걸림 = time.perf_counter() - t

    db = sqlite3.connect(os.path.join(여기, "판정.db"))
    db.execute("CREATE TABLE IF NOT EXISTS 조합검증 (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    db.execute("DELETE FROM 조합검증")
    db.executemany("INSERT INTO 조합검증 VALUES (?, ?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in 결과.items()])
    db.commit()

    표 = 요약(결과)
    충돌들 = {k: v["충돌"] for k, v in 결과.items() if v["충돌"]}
    with open(os.path.join(여기, "조합_요약.json"), "w") as f:
        json.dump({"요약": 표, "충돌": 충돌들}, f, ensure_ascii=False, indent=1)
    print(json.dumps(표, ensure_ascii=False, indent=1))
    print(f"충돌 {len(충돌들)}개 (예: {next(iter(충돌들.values()))})")
    불일치 = [k for k, v in 결과.items() if not v["충돌"] and not v["v3_일치"]]
    print("v3 결과 불일치:", 불일치[:10], len(불일치))
    print(f"조합 {len(결과)}개, {걸림:.1f} s")
    return not 불일치


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
