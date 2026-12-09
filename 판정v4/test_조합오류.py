"""조합 오류 시험 — 디자인 패턴 조합에서 흔한 오류 9가지를 심고, 판정 v4의 검사가 잡는지 본다 (변이 시험)

심는 오류                              성격
  원본       해석·소수가 같은 칸(허용)을 재정의        선언된 충돌
  M2         칸에 적지 않고 다른 칸(집계)을 재정의      정확도: 기능이 조용히 사라짐
  M3         협력 메서드에서 super() 호출 빠짐          정확도: 기능이 조용히 사라짐
  M4         클래스 몸체의 리스트를 인스턴스가 공유      보안: 요청 사이에 데이터가 섞임
  M5         상태를 판정마다 초기화하지 않음            정확도
  M6         프록시 캐시 키에서 차수가 빠짐              보안·정확도: 다른 설정의 결과를 돌려줌
  M7         작업 순서가 실행마다 달라짐                정확도: 재현성
  M8         패턴 안의 숫자 오타                        정확도
  M9         공용 계산 함수의 계수 오차 1e−7            정확도

검사
  칸선언만   예전 사전 검사 (믹스인이 적은 칸만 봄) — 비교용
  사전       조합/믹스인.충돌 = 칸 선언 + 형제가림 (조합을 만들기 전에 거부)
  사후       기존 방식 구현(따로 짠 기준)과 결과 비교 + 5회 반복 재현성
  격리       조합/격리.격리검사: 앞 요청이 다음 요청의 초기 상태를 바꾸는가
  인증구간   계산값이 의도한 식의 참값과 맞는가 (식 층, 허용 ±1e−9)
  pylint·mypy  설치되어 있으면 변이 소스의 주입한 줄에 경고가 나오는지 (비교용)
대상: 기능 11개의 하나짜리 11 + 둘짜리 55 = 66 조합, 조합마다 test_조합과 같은 판정 200회.
'검출'은 원본에서 나오지 않던 경고가 변이체에서 새로 나온 경우만 센다.
통과 조건: 원본에서 선언 충돌 말고는 아무 경고가 없고(오탐 0), 아홉 오류가 모두 사전·사후·격리 가운데 하나에 걸린다.

실행: python test_조합오류.py   → 판정.db 조합오류검증 테이블, 조합오류_요약.json (변이체마다 새 프로세스, 약 2분)
"""
import importlib.util
import itertools
import json
import os
import subprocess
import sys
import tempfile

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)
v4 = 여기

변이체 = {
    "원본": ("변이 없음 (기준선). 원래 있는 해석·소수 선언 충돌이 여기서 나온다", ""),
    "M2 선언 누락 덮어쓰기": ("녹화 믹스인이 칸에 적지 않은 집계를 재정의 → 녹화+최빈에서 최빈이 조용히 사라짐", '''
class 녹화M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.녹화 = deque(maxlen=256)

    def 효과기록(self, t, 값):
        self.녹화.append((t, 값))
        super().효과기록(t, 값)

    def 집계(self, 가중, 해):  # 주입: 칸에 선언하지 않은 재정의
        return float(가중 @ 해)
'''),
    "M3 협력 깨짐 (super 누락)": ("기록 믹스인의 효과기록이 super()를 부르지 않음 → 기록+녹화에서 녹화가 조용히 비어 있음", '''
class 기록M(기록틀):
    칸 = ("요청",)

    def __init__(self, **kw):
        super().__init__(**kw)
        self.기록 = []

    def 효과기록(self, t, 값):
        self.기록.append(t.__name__)  # 주입: super().효과기록 호출 빠짐
'''),
    "M4 공유 가변 상태": ("관찰 믹스인이 관찰값을 클래스 몸체의 리스트로 둠 → 모든 인스턴스가 한 리스트를 공유", '''
class 관찰M(H.판정틀):
    칸 = ("구독자",)
    관찰값 = []  # 주입: 클래스 몸체의 가변 값

    def __init__(self, **kw):
        super().__init__(**kw)
        self.구독자들 += [self.관찰값.append, lambda v: None]
'''),
    "M5 상태 초기화 누락": ("완화 믹스인이 완화횟수를 판정마다가 아니라 한 번만 초기화 → 세션 뒤쪽 기각이 완화되지 않음", '''
class 완화M(H.판정틀):
    칸 = ("기각",)
    기각효과 = 완화기각R

    def __init__(self, **kw):
        super().__init__(**kw)
        self.완화횟수 = 0  # 주입: 판정마다 초기화하지 않음
'''),
    "M6 프록시 키 누락": ("프록시 캐시 키에서 차수가 빠짐 → 상태가 차수를 바꿔도 예전 값을 돌려줌", '''
def 만들기(기능들, 변환=None):
    클래스들 = tuple(믹스인[f] for f in 기능들 if f in 믹스인) or (H.판정틀,)
    조합 = type("조합_" + "_".join(기능들), 클래스들, {})
    if 변환 is not None:
        조합 = 변환(조합)
    d = 조합()
    호출 = d.판정
    if "프록시" in 기능들:
        표, 이름 = {}, 조합.__name__

        def 호출(z, n, p, k, _f=d.판정):
            키 = (z, n, p, k, d.h, 이름)  # 주입: 키에서 차수가 빠짐
            v = 표.get(키)
            if v is None:
                v = 표[키] = _f(z, n, p, k)
            return v
    return d, 호출
'''),
    "M7 비결정 작업 순서": ("작업자풀이 대기열 양 끝에서 무작위로 작업을 꺼냄 → 상태가 있는 조합의 결과가 실행마다 달라짐", '''
def 실행(기능들, 작업목록, 변환=None, 일괄=False):
    d, 호출 = 만들기(기능들, 변환)
    if "작업자풀" in 기능들:
        결과 = [None] * len(작업목록)
        대기열 = deque(enumerate(작업목록))

        class 작업자(H.작업):
            def 한단계(self, 환):
                if not 대기열:
                    return H.끝
                i, 일 = 대기열.pop() if random.random() < 0.5 else 대기열.popleft()  # 주입: 순서가 실행마다 다름
                결과[i] = 호출(*일)
                return H.진행

        H.스케줄([작업자() for _ in range(3)], H.점화식_차례(3), None)
        return 결과
    return [호출(*일) for 일 in 작업목록]
'''),
    "M8 패턴 안의 수치 버그": ("합성 믹스인의 가중치 0.5가 0.6으로 잘못 적힘", '''
class 합성M(H.판정틀):
    칸 = ("연산자열",)

    def 연산자열(self, z):
        return [(0.6, z), (0.5, z.conjugate()), (1.0, -0.5 + 0j)]  # 주입: 가중치 0.5 → 0.6
'''),
    "M9 공용 계산 버그": ("골격의 파데 계수 하나가 1e−7만큼 틀림 → 모든 조합의 값이 조금씩 어긋남", '''
@lru_cache(maxsize=4096)
def 파데(x, m):
    c = [math.factorial(2 * m - j) * math.factorial(m)
         / (math.factorial(2 * m) * math.factorial(j) * math.factorial(m - j)) for j in range(m + 1)]
    c[1] *= 1 + 1e-7  # 주입: 계수 하나가 상대 1e−7 틀림
    z = sum(c[j] * x ** j for j in range(m + 1)) / sum(c[j] * (-x) ** j for j in range(m + 1))
    return abs(z), math.atan2(z.imag, z.real)
'''),
}

머리 = '''import math
import random
from collections import deque
from functools import lru_cache

import numpy as np

import 핵심 as H
from 조합.믹스인 import 기록틀, 완화기각R, 믹스인, 만들기
'''




def 적용(이름):
    """변이체 소스를 실행해 모듈을 바꿔치기한다 (이 프로세스 안에서만)."""
    import linecache
    import math
    import random
    from collections import deque
    from functools import lru_cache

    import numpy as np

    import 골격
    import 핵심 as H
    from 조합 import 믹스인 as V
    소스 = 변이체[이름][1]
    if not 소스:
        return
    ns = dict(math=math, random=random, deque=deque, lru_cache=lru_cache, np=np, H=H, 기록틀=V.기록틀,
              완화기각R=V.완화기각R, 믹스인=V.믹스인, 만들기=V.만들기)
    파일 = f"/변이체/{이름}.py"                              # 실제 코드처럼 소스를 읽을 수 있게 소스 캐시에 등록
    linecache.cache[파일] = (len(소스), None, 소스.splitlines(True), 파일)
    exec(compile(소스, 파일, "exec"), ns)
    키 = {"녹화M": "녹화", "기록M": "기록", "관찰M": "관찰", "완화M": "완화", "합성M": "합성"}
    for k, v in ns.items():
        if k in 키:
            V.믹스인[키[k]] = v
            setattr(V, k, v)
    if "만들기" in 소스:
        V.만들기 = ns["만들기"]
    if "def 실행" in 소스:
        V.실행 = ns["실행"]
    if "def 파데" in 소스:
        골격.파데 = H.파데 = ns["파데"]




def 칸선언만(V, 기능들):
    """예전 사전 검사: 믹스인이 적은 칸만 본다"""
    본 = {}
    for f in 기능들:
        for 칸 in getattr(V.믹스인.get(f), "칸", ()):
            if 칸 in {"요청", "구독자"}:
                continue
            if 칸 in 본:
                return True
            본[칸] = f
    return False


def 하나(이름):
    import random

    import 인증구간 as C
    import test_조합 as T
    from 조합 import 기존조합 as K
    from 조합 import 격리
    from 조합 import 믹스인 as V

    random.seed(0)
    적용(이름)
    조합들 = [(f,) for f in T.기능] + list(itertools.combinations(T.기능, 2))
    결과 = {k: [] for k in ("칸선언만", "사전", "사후", "격리", "인증구간")}
    for 조 in 조합들:
        키 = "+".join(조)
        if 칸선언만(V, 조):
            결과["칸선언만"].append(키)
        if V.충돌(list(조)):
            결과["사전"].append(키)
        V.캐시비우기()
        기준 = K.실행([f for f in 조 if f != "작업자풀"], T.작업목록, 전역캐시=True)
        결과들 = []
        for _ in range(5):
            V.캐시비우기()
            결과들.append(V.실행(list(조), T.작업목록))
        if (any(not T.같음(a, b) for a, b in zip(결과들[0], 기준))
                or not all(T.전부같음(결과들[0], x) for x in 결과들[1:])):
            결과["사후"].append(키)
        클래스들 = tuple(V.믹스인[f] for f in 조 if f in V.믹스인)
        if not 클래스들:
            continue
        if 격리.격리검사(type("격리_" + "_".join(조), 클래스들, {}), T.작업목록[:40]):
            결과["격리"].append(키)
        인증 = type("인증_" + "_".join(조), (C.인증구간M,) + 클래스들, {"층들": ("식",)})
        보통, d = type("보통_" + "_".join(조), 클래스들, {})(), 인증()
        고른 = set(range(0, len(T.작업목록), 25))
        for i, 일 in enumerate(T.작업목록):                     # 같은 세션을 계산용·인증용이 나란히 따라간다
            v = 보통.판정(*일)
            d.허용범위 = ((v - 1e-9 * max(1.0, abs(v)), v + 1e-9 * max(1.0, abs(v)))
                        if i in 고른 and isinstance(v, float) else None)
            if isinstance(d.판정(*일), C.식반례):
                결과["인증구간"].append(키)
                break
    return 결과


def 정적도구(이름):
    """변이체 소스를 파일로 써서 pylint·mypy를 돌리고, 주입한 줄에 나온 메시지만 센다."""
    소스 = 변이체[이름][1]
    있음 = {m: importlib.util.find_spec(m) is not None for m in ("pylint", "mypy")}
    if not 소스 or not any(있음.values()):
        return {"pylint": [] if 있음["pylint"] else None, "mypy": [] if 있음["mypy"] else None}
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "변이.py")
        전체 = 머리 + 소스
        open(p, "w", encoding="utf-8").write(전체)
        주입 = {i + 1 for i, l in enumerate(전체.splitlines()) if "# 주입" in l}
        env = dict(os.environ, PYTHONPATH=v4)
        r = subprocess.run([sys.executable, "-m", "pylint", "--output-format=json", "--disable=C,R", p],
                           capture_output=True, text=True, env=env, cwd=d)
        pl = [f'{m["symbol"]}:{m["line"]}' for m in json.loads(r.stdout or "[]") if m["line"] in 주입]
        r = subprocess.run([sys.executable, "-m", "mypy", "--ignore-missing-imports", "--check-untyped-defs",
                            "--no-error-summary", p], capture_output=True, text=True, env=env, cwd=d)
        my = [l for l in r.stdout.splitlines() if any(f":{n}:" in l for n in 주입)]
    return {"pylint": pl, "mypy": my}




def main():
    from 보안 import 저장소
    원자료 = {}
    for 이름 in 변이체:
        r = subprocess.run([sys.executable, __file__, 이름], capture_output=True, text=True, cwd=여기)
        원자료[이름] = json.loads(r.stdout) if r.returncode == 0 else {"오류": r.stderr[-500:]}
        원자료[이름]["정적"] = 정적도구(이름)
    원본 = 원자료["원본"]
    표 = {}
    for 이름, (설명, _) in 변이체.items():
        r = 원자료[이름]
        줄 = {k: (sorted(r[k]) if 이름 == "원본" else sorted(set(r[k]) - set(원본[k])))
             for k in ("칸선언만", "사전", "사후", "격리", "인증구간")}
        줄.update({k: r["정적"][k] for k in ("pylint", "mypy")})
        표[이름] = {"설명": 설명, **줄}
    검사들 = ("칸선언만", "사전", "사후", "격리", "인증구간", "pylint", "mypy")
    print(f"{'':24s}" + "".join(f"{k:>9s}" for k in 검사들))
    for 이름, 줄 in 표.items():
        print(f"{이름:24s}" + "".join(f"{('-' if 줄[k] is None else ('잡음' if 줄[k] else '놓침')):>9s}" for k in 검사들))
    합계 = {k: sum(bool(표[n][k]) for n in 표) for k in 검사들}
    print(f"{'잡은 개수 (9개 중)':22s}" + "".join(f"{합계[k]:>9d}" for k in 검사들))
    원본경고 = [k for k in ("사전", "사후", "격리", "인증구간") for c in 표["원본"][k] if c != "해석+소수"]
    모두 = all(any(표[n][k] for k in ("사전", "사후", "격리")) for n in 표)
    print(f"원본 오탐: {원본경고 or '없음'} / 아홉 오류가 모두 사전·사후·격리 가운데 하나에 걸림: {모두}")
    json.dump({"표": 표, "합계": 합계}, open(os.path.join(여기, "조합오류_요약.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    db = 저장소.열기(os.path.join(여기, "판정.db"))
    try:
        저장소.저장(db, "조합오류검증", [(f"변이.{n.split()[0]}", 줄) for n, 줄 in 표.items()]
                  + [("합계", 합계), ("판정", {"원본오탐": 원본경고, "모두검출": 모두})], 비우기=True)
    finally:
        db.close()
    return not 원본경고 and 모두


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(json.dumps(하나(sys.argv[1]), ensure_ascii=False))
    else:
        raise SystemExit(0 if main() else 1)
