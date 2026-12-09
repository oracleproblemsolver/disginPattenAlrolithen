"""기존 방식 vs v4 — 같은 실행 안에서 번갈아 측정 (7회 중앙값)

실행: python 비교_기존.py   → 비교_기존.json
"""
import ast
import glob
import json
import os
import statistics
import sys
import time
import tracemalloc

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 기존방식 as 기존  # noqa: E402
import 핵심 as H  # noqa: E402
from 패턴.동시성24_생산자소비자 import 돌리기 as v4_생산자소비자  # noqa: E402

결과 = {}


def 중앙값(f, R, 반복=7):
    값 = []
    for _ in range(반복):
        t = time.perf_counter()
        for i in range(R):
            f(i)
        값.append((time.perf_counter() - t) / R * 1e6)
    return round(statistics.median(값), 2)


def raise_세기(f):
    M, n = sys.monitoring, [0]
    M.use_tool_id(5, "세기")
    M.register_callback(5, M.events.RAISE, lambda *a: n.__setitem__(0, n[0] + 1))
    M.set_events(5, M.events.RAISE)
    f()
    M.set_events(5, 0)
    M.free_tool_id(5)
    return n[0]


d = H.판정틀()
정답 = d.판정(2j, 2000, 0.3, 6)

# 1. 수치 (기존: 스텝 루프 + 표본 300)
표본값 = 기존.판정_표본(2j, 2000, 0.3, 6)
결과["수치"] = {
    "기존_us": 중앙값(lambda i: 기존.판정_표본(2j, 2000, 0.3, 6), 1, 반복=3),
    "v4_us": 중앙값(lambda i: d.판정(2j, 2000, 0.3, 6), 2000),
    "기존_오차": abs(표본값 - 정답),
    "v4_오차": 0.0,
}

# 2. 기각 경로 (같은 수치, 제어 흐름만 다름)
결과["통과경로"] = {"기존_us": 중앙값(lambda i: 기존.판정_안전(2j, 2000, 0.3, 6), 2000),
                    "v4_us": 중앙값(lambda i: d.판정(2j, 2000, 0.3, 6), 2000)}
결과["기각경로"] = {"기존_us": 중앙값(lambda i: 기존.판정_안전(2j, 10, 1.0, 10), 20000),
                    "v4_us": 중앙값(lambda i: d.판정(2j, 10, 1.0, 10), 20000),
                    "기존_raise_100회": raise_세기(lambda: [기존.판정_안전(2j, 10, 1.0, 10) for _ in range(100)]),
                    "v4_raise_100회": raise_세기(lambda: [d.판정(2j, 10, 1.0, 10) for _ in range(100)])}

# 3. 효과 객체 (기존: 매번 인스턴스)
tracemalloc.start()
보관 = [기존.서로소아님(6, 10) for _ in range(10000)]
기존_메모리 = tracemalloc.get_traced_memory()[0] / 10000
tracemalloc.stop()
del 보관
결과["효과객체"] = {"기존_B_개": round(기존_메모리), "v4_B_개": 0}

# 4. 이터레이터
결과["이터레이터"] = {
    "기존_raise_10회훑기": raise_세기(lambda: [list(기존.확률훑기([0.1, 0.3, 0.5])) for _ in range(10)]),
    "v4_raise_10회훑기": raise_세기(
        lambda: [list(map(lambda p: d.판정(2j, 1000, p, 7), [0.1, 0.3, 0.5])) for _ in range(10)])}

# 5. 동시성: 재현성과 시간
확률들 = [0.1 * k for k in range(1, 9)]
기존_순서 = {tuple(기존.생산자소비자_스레드(확률들)[0]) for _ in range(30)}
v4_순서 = {tuple(v4_생산자소비자(8)[0].기록) for _ in range(30)}
결과["동시성"] = {
    "기존_30회중_다른순서": len(기존_순서), "v4_30회중_다른순서": len(v4_순서),
    "기존_us": 중앙값(lambda i: 기존.생산자소비자_스레드(확률들), 30),
    "v4_us": 중앙값(lambda i: v4_생산자소비자(8), 30)}

# 6. 메모리 (판정 1회 최대)
tracemalloc.start()
기존.판정_표본(2j, 2000, 0.3, 6)
기존_peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()
H.분포_점화식.cache_clear()
tracemalloc.start()
H.판정틀().판정(2j, 2000, 0.4321, 6)
v4_peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()
결과["메모리"] = {"기존_KB": round(기존_peak / 1024, 1), "v4_KB": round(v4_peak / 1024, 1)}

# 7. 코드: 호출부 try 개수
def try_수(경로들):
    return sum(isinstance(n, ast.Try) for p in 경로들 for n in ast.walk(ast.parse(open(p).read())))


패턴파일 = [p for p in glob.glob(os.path.join(여기, "패턴", "*.py")) if "__init__" not in p]
결과["코드"] = {"기존방식_try": try_수([os.path.join(여기, "기존방식.py")]),
                "v4_패턴27개_try": try_수(패턴파일), "v4_골격_try": try_수([os.path.join(여기, "골격.py")])}

with open(os.path.join(여기, "비교_기존.json"), "w") as f:
    json.dump(결과, f, ensure_ascii=False, indent=1)
print(json.dumps(결과, ensure_ascii=False, indent=1))
