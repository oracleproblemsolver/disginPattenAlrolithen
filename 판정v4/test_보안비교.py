"""시큐어 코딩끼리 비교: 기존 방식 + 보안  vs  v4 (보안 기본 탑재)

  기존B        : 기존 방식 + 전역 캐시, 보안 없음 (기준선)
  기존B+보안   : 같은 입력 검사(raise) + 호출부 try/except + 구독자 격리 + 프록시는 결과 캐시 → 미스일 때 검사
  v4           : 판정틀(검문·경계) 훅 경로
  v4 가속      : 특수화 + 일괄 판정 (일괄 경로도 검문)

부하 두 가지 (세션 = 판정 200회, 세션마다 캐시를 비움)
  정상 부하 : 모두 유효한 입력 → 네 방식 모두 측정
  혼합 부하 : 25회마다 잘못된 입력 (음수 횟수, 확률 1.5, NaN 연산자, 기준 0) → 보안 방식 셋만 측정
결과 일치: 혼합 부하에서 기존B+보안(순차) 과 v4 의 결과(값·거부 항목·기각)가 같은가
실행: python test_보안비교.py → 판정.db 보안비교 테이블, 보안비교_요약.json
"""
import itertools
import json
import os
import statistics
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 가속  # noqa: E402
import 보안.검문 as 검문  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 조합 import 기존조합 as K  # noqa: E402
from 조합 import 믹스인 as V  # noqa: E402
from test_조합 import 기능, 작업목록  # noqa: E402

잘못된 = [(2j, -1, 0.3, 7), (2j, 100, 1.5, 7), (complex("nan"), 100, 0.3, 7), (2j, 100, 0.3, 0)]
혼합목록 = [잘못된[(i // 25) % 4] if i % 25 == 24 else 일 for i, 일 in enumerate(작업목록)]


def 정규화(x):
    if isinstance(x, float):
        return ("값", round(x, 9))
    if hasattr(x, "항목"):
        return ("거부", x.항목)
    return ("기각", getattr(x, "기준", None), getattr(x, "길이", None))


def 세션(방식, 기능들, 목록):
    검문._연산자검사.cache_clear()
    if 방식 == "기존B":
        return K.실행(기능들, 목록, 전역캐시=True)
    if 방식 == "기존B+보안":
        return K.실행(기능들, 목록, 전역캐시=True, 보안=True)
    V.캐시비우기()
    if 방식 == "v4":
        return V.실행(기능들, 목록)
    return V.실행(기능들, 목록, 변환=가속.특수화, 일괄=True)


def 시간(방식, 기능들, 목록):
    세션(방식, 기능들, 목록)
    값 = []
    for _ in range(3):
        t = time.perf_counter()
        세션(방식, 기능들, 목록)
        값.append((time.perf_counter() - t) * 1e3)
    return round(statistics.median(값), 3)


def 하나(기능들):
    warnings.filterwarnings("ignore")
    기능들 = list(기능들)
    if V.충돌(기능들):
        return None
    순차 = [f for f in 기능들 if f != "작업자풀"]
    기준 = [정규화(x) for x in 세션("기존B+보안", 순차, 혼합목록)]
    v4 = [정규화(x) for x in 세션("v4", 기능들, 혼합목록)]
    v4가속 = [정규화(x) for x in 세션("v4가속", 기능들, 혼합목록)]
    return "+".join(기능들), {
        "일치_v4": v4 == 기준, "일치_v4가속": v4가속 == 기준, "거부수": sum(x[0] == "거부" for x in 기준),
        "정상_ms": {m: 시간(m, 기능들, 작업목록) for m in ("기존B", "기존B+보안", "v4", "v4가속")},
        "혼합_ms": {m: 시간(m, 기능들, 혼합목록) for m in ("기존B+보안", "v4", "v4가속")},
    }


def main():
    조합들 = [c for k in (1, 2, 3) for c in itertools.combinations(기능, k)] + [tuple(f for f in 기능 if f != "소수")]
    with ProcessPoolExecutor() as 풀:
        결과 = dict(r for r in 풀.map(하나, 조합들, chunksize=4) if r is not None)

    def 비(부하, a, b, 거름=lambda v: True):
        xs = [v[부하][a] / v[부하][b] for v in 결과.values() if 거름(v)]
        return {"중앙": round(statistics.median(xs), 2), "하위10%": round(sorted(xs)[len(xs) // 10], 2),
                "최소": round(min(xs), 2), "b가_빠른_조합": f"{sum(x > 1 for x in xs)}/{len(xs)}"}

    요약 = {
        "결과일치_v4": f"{sum(v['일치_v4'] for v in 결과.values())}/{len(결과)}",
        "결과일치_v4가속": f"{sum(v['일치_v4가속'] for v in 결과.values())}/{len(결과)}",
        "보안비용_기존 (기존B+보안 ÷ 기존B, 정상부하)": 비("정상_ms", "기존B+보안", "기존B"),
        "기존B+보안 ÷ v4 (정상부하)": 비("정상_ms", "기존B+보안", "v4"),
        "기존B+보안 ÷ v4가속 (정상부하)": 비("정상_ms", "기존B+보안", "v4가속"),
        "기존B+보안 ÷ v4 (혼합부하)": 비("혼합_ms", "기존B+보안", "v4"),
        "기존B+보안 ÷ v4가속 (혼합부하)": 비("혼합_ms", "기존B+보안", "v4가속"),
    }
    프록시 = {k: v for k, v in 결과.items() if "프록시" in k.split("+")}
    xs = [v["혼합_ms"]["기존B+보안"] / v["혼합_ms"]["v4가속"] for v in 프록시.values()]
    요약["기존B+보안 ÷ v4가속 (프록시 포함 조합, 혼합부하)"] = {
        "중앙": round(statistics.median(xs), 2), "최소": round(min(xs), 2),
        "b가_빠른_조합": f"{sum(x > 1 for x in xs)}/{len(xs)}"}
    xs = [v["정상_ms"]["기존B+보안"] / v["정상_ms"]["v4가속"] for v in 프록시.values()]
    요약["기존B+보안 ÷ v4가속 (프록시 포함 조합, 정상부하)"] = {
        "중앙": round(statistics.median(xs), 2), "최소": round(min(xs), 2),
        "b가_빠른_조합": f"{sum(x > 1 for x in xs)}/{len(xs)}"}

    db = 저장소.열기(os.path.join(여기, "판정.db"))
    거부 = 저장소.저장(db, "보안비교", list(결과.items()), 비우기=True)
    with open(os.path.join(여기, "보안비교_요약.json"), "w") as f:
        json.dump(요약, f, ensure_ascii=False, indent=1)
    print(json.dumps(요약, ensure_ascii=False, indent=1))
    불일치 = [k for k, v in 결과.items() if not (v["일치_v4"] and v["일치_v4가속"])]
    print("불일치:", 불일치[:10], len(불일치), "| 저장 거부:", 거부)
    return not 불일치 and not 거부


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
