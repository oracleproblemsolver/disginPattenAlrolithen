"""확인 — 부수적인 정확도 확인 (틀이 이미 구조로 보장하는 것을 실제로 재 본다)

  1 참값 대조   기본 판정값을 따로 짠 고정밀 계산(mpmath 50자리: 이항 계수·파데 다항식·거듭제곱)과 비교
  2 조합 성질   패턴 클래스 31개의 하나짜리·둘짜리 조합 전부(496개) + 셋짜리 조합 표본 600개
                · 조합 거부는 '하나 칸 겹침 · 사슬 칸 차례 미정 · 캐시 + 상태적 · 병렬 + 상태' 와 정확히 같다 (따로 계산한 기대와 비교)
                · 재현: 새 판정기로 같은 작업 → 같은 값
                · 순서: 패턴들을 거꾸로 적어도 같은 값
                · 세션 독립: 상태적 패턴이 없으면 세션 중간의 값 = 새 판정기의 값
                · 투명: 투명 패턴을 빼도 같은 값
                · 일괄 = 순차: 일괄판정(가속 또는 실행 패턴) 결과가 한 판정기로 차례로 판정한 결과와 같다
  3 인증구간    여러 조합의 판정값이 의도한 식(식 층)의 인증 구간과 맞는가 (±1e−9 범위로 증명이 나오는가)
  4 명세        모든 패턴(판정틀 32개 + 문서틀 7개)의 명세_ 를 돌린다 — 패턴 하나의 의도가 지켜지는가, 명세 없는 값 패턴(경고)
결과: 판정.db 확인 테이블, 확인_결과.json
"""
import itertools
import json
import math
import os
import random
import sys
import tempfile

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 인증구간  # noqa: E402
import 틀  # noqa: E402
from 패턴들 import 표준  # noqa: E402
from 패턴들.행동17_중재자 import 중재자  # noqa: E402
from 보안 import 저장소  # noqa: E402

작업 = [(2j, 300, 0.3, 7), (1 + 3j, 200, 0.7, 6), (-0.5, 150, 0.5, 9), (2j, 10, 1.0, 10), (0.5j, 64, 0.0, 1),
      ([1j, -2.0], 120, tuple((i % 7 + 1) / 8 for i in range(120)), 5)]


def 참값(z, n, p, k, m=2):
    import mpmath as mp
    mp.mp.dps = 50
    x = mp.mpc(z) / n
    c = [mp.factorial(2 * m - j) * mp.factorial(m) / (mp.factorial(2 * m) * mp.factorial(j) * mp.factorial(m - j))
         for j in range(m + 1)]
    R = mp.polyval(c[::-1], x) / mp.polyval(c[::-1], -x)
    합 = 값 = mp.mpf(0)
    for N in range(n + 1):
        if math.gcd(N, k) != 1:
            continue
        P = mp.binomial(n, N) * mp.mpf(p) ** N * (1 - mp.mpf(p)) ** (n - N) if 0 < p < 1 else mp.mpf(N == round(p * n))
        합 += P
        값 += P * mp.re(R ** N)
    return None if 합 == 0 else float(값 / 합)


def 같음(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return a == b or abs(a - b) <= 1e-12 * max(1.0, abs(a))
    return a == b


def 모두같음(xs, ys):
    return len(xs) == len(ys) and all(같음(a, b) for a, b in zip(xs, ys))


def 기대거부(묶음):
    for 칸, (규칙, _) in 틀.칸들.items():
        채움 = [P for P in 묶음 if 칸 in P.칸구현]
        if 규칙 == "하나" and len(채움) > 1:
            return True
        if 규칙 == "사슬" and len({P.순서 for P in 채움}) < len(채움):
            return True
    if any("캐시" in P.칸구현 for P in 묶음) and any(P.성질 == "상태적" for P in 묶음):
        return True
    return any(P.병렬 for P in 묶음) and any(P.성질 == "상태적" or P.상태범위 == "판정" or "캐시" in P.칸구현 for P in 묶음)


def 주입(묶음):
    d = {}
    for P in 묶음:
        if "db경로" in P.필요:
            d["db경로"] = os.path.join(tempfile.mkdtemp(), "캐시.db")
        if "중재자" in P.필요:
            d["중재자"], d["이름표"] = 중재자(), "가"
    return d


def 조합성질(묶음들):
    세기 = dict(조합=0, 거부=0, 거부_기대와_다름=0, 재현_실패=0, 순서_실패=0, 세션_실패=0, 투명_실패=0, 일괄_실패=0)
    틀린 = []
    for 묶음 in 묶음들:
        세기["조합"] += 1
        D = 틀.조합(*묶음)
        if bool(D.조합문제) != 기대거부(묶음):
            세기["거부_기대와_다름"] += 1
            틀린.append(("거부", [P.이름 for P in 묶음]))
        if D.조합문제:
            세기["거부"] += 1
            continue
        주 = 주입(묶음)
        세션 = D(**주)
        a = [세션.판정(*일) for 일 in 작업]
        새들 = [D(**주입(묶음)).판정(*일) for 일 in 작업]                     # 작업마다 새 판정기
        재현 = D(**주입(묶음))
        세기["재현_실패"] += not 모두같음(a, [재현.판정(*일) for 일 in 작업])
        거꾸로 = 틀.조합(*묶음[::-1])(**주입(묶음))
        세기["순서_실패"] += not 모두같음(a, [거꾸로.판정(*일) for 일 in 작업])
        if all(P.성질 != "상태적" for P in 묶음):
            세기["세션_실패"] += not 모두같음(a, 새들)
        남은 = tuple(P for P in 묶음 if P.성질 != "투명")
        if len(남은) < len(묶음):
            빼고 = 틀.조합(*남은)(**주입(남은))
            if not 모두같음(a, [빼고.판정(*일) for 일 in 작업]):
                세기["투명_실패"] += 1
                틀린.append(("투명", [P.이름 for P in 묶음]))
        if not 모두같음(D(**주입(묶음)).일괄판정(작업), a):           # a = 판정기 하나로 차례로
            세기["일괄_실패"] += 1
            틀린.append(("일괄", [P.이름 for P in 묶음]))
    return 세기, 틀린[:10]


def 인증확인():
    from 패턴들 import 등록부 as T
    조합들 = [(), ("홀수",), ("최빈",), ("중앙값",), ("정밀군",), ("켤레평균",), ("홀수이상2", "중앙값"), ("소수", "최빈")]
    입력들 = [(2j, 400, 0.3, 7), (-1.0, 300, 0.6, 6), (1 + 2j, 200, 1.0, 3)]
    결과 = {}
    for c in 조합들:
        d = 틀.조합(*(T[x] for x in c))()
        for 일 in 입력들:
            v = d.판정(*일)
            if not isinstance(v, float):
                결과[f"{'+'.join(c) or '기본'}|{일[0]}|{일[1]}"] = "기각(대상 아님)"
                continue
            r = 인증구간.인증(d, 일, (v - 1e-9 * max(1, abs(v)), v + 1e-9 * max(1, abs(v))), ("식",))
            결과[f"{'+'.join(c) or '기본'}|{일[0]}|{일[1]}"] = type(r).__name__
    return 결과


def main():
    보고 = {}
    try:
        import mpmath  # noqa: F401
        오차 = []
        for 일 in 작업[:5]:
            v, 참 = 틀.판정틀().판정(*일), 참값(*일)
            오차.append(None if 참 is None and isinstance(v, 틀.서로소아님) else abs(v - 참) / max(1.0, abs(참)))
        보고["참값대조"] = {"입력": 5, "최대상대오차": max(e for e in 오차 if e is not None), "기각일치": sum(e is None for e in 오차)}
    except ImportError:
        보고["참값대조"] = "mpmath 없음 — 건너뜀"
    print("참값 대조:", 보고["참값대조"])

    하나둘 = [(P,) for P in 표준] + list(itertools.combinations(표준, 2))
    셋 = random.Random(20261210).sample(list(itertools.combinations(표준, 3)), 600)
    세기, 틀린 = 조합성질(하나둘 + 셋)
    보고["조합성질"] = 세기
    보고["조합성질_틀린예"] = 틀린
    print("조합 성질:", 세기, 틀린 or "")
    import 다른틀.문서틀 as 문서
    명세 = {}
    for P in list(표준) + list(문서.표준):
        명세[P.이름] = 틀.명세확인(P, **주입((P,)))
    보고["명세"] = {"패턴": len(명세), "명세 수": sum(len(틀.명세들(P)) for P in list(표준) + list(문서.표준)),
                  "어긋남": {k: v for k, v in 명세.items() if v}, "경고": [P.이름 for P in list(표준) + list(문서.표준) if P.경고]}
    print("명세:", 보고["명세"])
    보고["인증구간"] = 인증확인()
    인증요약 = {k: sum(v == k for v in 보고["인증구간"].values()) for k in set(보고["인증구간"].values())}
    print("인증구간 (±1e−9 범위):", 인증요약)
    with open(os.path.join(여기, "확인_결과.json"), "w", encoding="utf-8") as f:
        json.dump(보고, f, ensure_ascii=False, indent=1, default=str)
    거부 = 저장소.기록("확인", [(k, v) for k, v in 보고.items()])
    대조 = 보고["참값대조"]
    return ((isinstance(대조, str) or 대조["최대상대오차"] < 1e-12) and not 거부
            and all(v == 0 for k, v in 세기.items() if k.endswith("실패") or k.endswith("다름"))
            and set(인증요약) <= {"증명", "기각(대상 아님)"} and not 보고["명세"]["어긋남"] and not 보고["명세"]["경고"])


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
