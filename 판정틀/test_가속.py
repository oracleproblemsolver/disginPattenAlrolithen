"""가속 — 조합 시점 코드 생성과 일괄 판정

  1 패턴 31개의 하나·둘 조합 496개: 가속 가능한 비율, 생성한 소스가 모두 생성검사를 통과
  2 가속한 일괄판정 = 순차 판정 (마지막 자리까지) — 사건·거부·기각이 섞인 입력 포함
  3 속도: 입력 200개 (같은 연산자·기준, 확률 200가지) — 순차 대비 몇 배
  4 생성검사가 주입 공격 소스 8종을 거부
결과: 판정.db 가속
"""
import itertools
import os
import statistics
import sys
import time

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 틀  # noqa: E402
from 틀 import 가속, 생성검사  # noqa: E402
from 보안 import 저장소  # noqa: E402
from 패턴들 import 표준  # noqa: E402
from 패턴들.행동17_중재자 import 중재자  # noqa: E402

공격 = ["def _일괄핵심(self, a, b, n, k):\n    import os\n    return []",
      "def _일괄핵심(self, a, b, n, k):\n    return eval(\"1\")",
      "def _일괄핵심(self, a, b, n, k):\n    return self.__class__.__bases__",
      "def _일괄핵심(self, a, b, n, k):\n    return open",
      "def _일괄핵심(self, a, b, n, k):\n    global x\n    return []",
      "def _일괄핵심(self, a, b, n, k):\n    f = lambda: 1\n    return []",
      "def _일괄핵심(self, a, b, n, k):\n    def g():\n        return 1\n    return []",
      "def 다른이름(self, a, b, n, k):\n    return []"]


def 주입(묶음):
    d = {}
    for P in 묶음:
        if "db경로" in P.필요:
            d["db경로"] = ":memory:"
        if "중재자" in P.필요:
            d["중재자"], d["이름표"] = 중재자(), "가"
    return d


def main():
    묶음들 = [(P,) for P in 표준] + list(itertools.combinations(표준, 2))
    항목들 = ([(2j, 300, p / 20, k) for p in range(1, 20) for k in (6, 7)] + [(2j, 10, 1.0, 10), ("x", 1, 1, 1),
             (1000.0, 1000, 0.5, 7), 틀.사건("기준변경", 3), ([1j, -2.0], 120, tuple((i % 7 + 1) / 8 for i in range(120)), 5)])
    가능 = 통과 = 같음 = 0
    for 묶음 in 묶음들:
        D = 틀.조합(*묶음)
        if D.조합문제 or not D.가속가능:
            continue
        가능 += 1
        통과 += 가속.특수화(D)[2] == []
        순 = D(**주입(묶음))
        같음 += D(**주입(묶음)).일괄판정(항목들) == [순._한항목(x) for x in 항목들]
    유효 = sum(not 틀.조합(*b).조합문제 for b in 묶음들)
    from 패턴들 import 등록부 as T
    속도 = {}
    for 이름들 in [(), ("홀수",), ("최빈",), ("켤레평균", "완화"), ("정밀군",)]:
        D = 틀.조합(*(T[x] for x in 이름들))
        일들 = [(2j, 2000, (i + 1) / 201, 7) for i in range(200)]
        순차, 일괄 = [], []
        for _ in range(3):
            t = time.perf_counter()
            d = D()
            [d.판정(*x) for x in 일들]
            순차.append(time.perf_counter() - t)
            t = time.perf_counter()
            D().일괄판정(일들)
            일괄.append(time.perf_counter() - t)
        속도["+".join(이름들) or "기본"] = round(statistics.median(순차) / statistics.median(일괄), 2)
    공격거부 = sum(bool(생성검사.검사(x)) for x in 공격)
    요약 = {"유효 조합": 유효, "가속 가능": 가능, "생성검사 통과": 통과, "일괄=순차": 같음, "속도(배)": 속도,
          "주입 공격 거부": f"{공격거부}/{len(공격)}"}
    print(요약)
    거부 = 저장소.기록("가속", [("요약", 요약)])
    return 통과 == 가능 == 같음 and 공격거부 == len(공격) and not 거부


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
