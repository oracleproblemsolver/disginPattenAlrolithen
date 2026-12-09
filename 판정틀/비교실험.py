"""비교실험 — 같은 실수를 일반 믹스인과 판정틀에 똑같이 넣으면 어떻게 되는가

실수마다 두 방식으로 '같은 의도, 같은 실수'를 짜서 돌리고, 결과를 다섯 가지로 나눈다.
    조용히 틀림   값은 나오지만 의도와 다름 (가장 위험: 아무도 모른다)
    예외로 중단   판정이 예외를 던지고 결과를 잃음 (서버라면 500)
    거부          정의하거나 조합할 때 사유와 함께 거부 (실행 전에 드러남)
    값으로 드러남 판정은 끝나고, 결과가 칸오류·기각 같은 값으로 문제를 알림
    정상          의도대로 동작 (그 실수가 틀에서는 일어날 수 없는 경우 포함)
두 번째 표: 실수가 없는 올바른 패턴끼리의 조합에서 두 방식의 값이 같은가 (틀이 뜻을 바꾸지 않았는가).
세 번째 표: 판정 한 번의 시간 (틀의 비용).
결과: 비교실험_결과.json
"""
import itertools
import json
import os
import sys
import time
import warnings
from collections import deque

import numpy as np

여기 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, 여기)

import 틀  # noqa: E402
from 비교 import 일반믹스인 as G  # noqa: E402
from 패턴들 import 등록부 as T  # noqa: E402
from 틀 import 패턴, 판정예외, 서로소아님  # noqa: E402

작업 = [(2j, 2000, p, k) for p in (0.1, 0.3, 0.5, 0.7, 0.9) for k in (6, 7)]


def 돌림(f):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            return ("값", f())
        except Exception as e:                              # noqa: BLE001 — 실험: 예외도 결과로 센다
            return ("예외", type(e).__name__)


def 같음(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 1e-12 * max(1.0, abs(a))
    if isinstance(a, 판정예외) or isinstance(b, 판정예외):
        return type(a) is type(b) and a.args == b.args
    return type(a) is type(b) and a == b


def 분류(나온, 의도):
    """나온 = ("값", v) | ("예외", 이름).  의도 = 의도한 값 목록, 또는 None(의도 자체가 성립하지 않아 거부가 정답)"""
    종류, v = 나온
    if 종류 == "예외":
        return "예외로 중단"
    vs = v if isinstance(v, list) else [v]
    if any(isinstance(x, (틀.조합거부,)) for x in vs):
        return "거부"
    if any(isinstance(x, 틀.칸오류) for x in vs):
        return "값으로 드러남"
    if 의도 is None:
        return "조용히 틀림"
    if any(isinstance(x, float) and not np.isfinite(x) for x in vs):
        return "조용히 틀림"
    return "정상" if len(vs) == len(의도) and all(같음(a, b) for a, b in zip(vs, 의도)) else "조용히 틀림"


def 세션(cls, 일들=작업):
    d = cls()
    return [d.판정(*일) for 일 in 일들]


# ═══ 실수들 ═══
def 실수1():
    """같은 칸에 전략 둘 (최빈 + 중앙값): 무엇을 집계할지 정해지지 않은 조합"""
    return (분류(돌림(lambda: 세션(G.조합("최빈", "중앙값"))), None),
            분류(돌림(lambda: 세션(틀.조합(T["최빈"], T["중앙값"]))), None),
            "일반: MRO 앞쪽(최빈)만 남고 중앙값은 조용히 사라짐 / 틀: 하나만 채우는 칸이라 조합 거부")


def 실수2():
    """변환 둘을 상속 순서만 바꿔 조합 (켤레평균·주파수이동): 의도는 '켤레평균 다음 이동' 하나"""
    의도 = 세션(틀.조합(T["켤레평균"], T["주파수이동"]))         # 순서 10 → 20 (선언)
    일반 = [돌림(lambda: 세션(G.조합("켤레평균", "주파수이동"))), 돌림(lambda: 세션(G.조합("주파수이동", "켤레평균")))]
    판정틀 = [돌림(lambda: 세션(틀.조합(T["켤레평균"], T["주파수이동"]))),
           돌림(lambda: 세션(틀.조합(T["주파수이동"], T["켤레평균"])))]
    일 = "조용히 틀림" if any(분류(x, 의도) != "정상" for x in 일반) else "정상"
    판 = "정상" if all(분류(x, 의도) == "정상" for x in 판정틀) else "조용히 틀림"

    class 순서없는이동(패턴):                               # 틀에서 순서를 선언하지 않으면 (둘 다 0)
        def 연산자(나, 쌍들):
            return [(w, z + 0.5j) for w, z in 쌍들]

    class 순서없는켤레(패턴):
        def 연산자(나, 쌍들):
            return [(w / 2, z) for w, z in 쌍들] + [(w / 2, z.conjugate()) for w, z in 쌍들]
    미선언 = 분류(돌림(lambda: 세션(틀.조합(순서없는켤레, 순서없는이동))), None)
    return 일, 판, f"일반: 상속 순서에 따라 값이 다름 (MRO가 차례를 정함) / 틀: 선언한 순서로 고정, 순서를 선언하지 않으면 {미선언}"


def 실수3():
    """협력 메서드에서 super() 누락 (홀수 필터가 기반의 서로소 마스크를 잇지 않음)"""
    class 홀수_누락M(G.기본판정):
        def 허용(self, N, k):
            return N % 2 == 1                                # super().허용(N, k) & … 를 빠뜨림
    의도 = 세션(G.조합("홀수"))

    class 홀수_틀(패턴):                                    # 틀에서는 같은 코드가 곧 올바른 코드 (AND는 틀이 한다)
        def 허용(나, N, 기준):
            return N % 2 == 1
    return (분류(돌림(lambda: 세션(홀수_누락M)), 의도), 분류(돌림(lambda: 세션(틀.조합(홀수_틀))), 의도),
            "일반: 서로소 조건이 조용히 빠짐 / 틀: super()가 없다 — 교집합은 틀이 만든다 (일어날 수 없음)")


def 실수4():
    """상태를 클래스 몸체에 둠 (관찰값 목록을 모든 인스턴스가 공유) — 보안: 앞 요청의 결과가 다음 요청에 보임"""
    class 관찰_공유M(G.기본판정):
        값들 = []

        def __init__(self):
            super().__init__()
            self.구독자들.append(self.값들.append)

    def 일반():
        a, b = 관찰_공유M(), 관찰_공유M()
        a.판정(*작업[0])
        return list(b.값들)                                  # 새 요청(b)이 앞 요청(a)의 결과를 본다

    class 관찰_공유(패턴):
        성질 = "투명"
        값들 = []

        def 관찰(나, 기록):
            나.값들.append(기록.결과)

    def 판정틀():
        D = 틀.조합(관찰_공유)
        a, b = D(), D()
        return [a.판정(*작업[0])] + list(getattr(b.패턴(관찰_공유), "값들", []))
    return (분류(돌림(일반), []), 분류(돌림(판정틀), None),
            "일반: 새 인스턴스가 앞 요청의 값을 봄 / 틀: 클래스 몸체의 가변 값은 정의 거부 (상태 = {…} 로 선언하게 함)")


def 실수5():
    """판정마다 초기화해야 할 횟수를 생성자에서만 초기화 (완화)"""
    class 완화_누락M(G.기본판정):
        def __init__(self):
            super().__init__()
            self.완화횟수 = 0                                # 판정마다가 아니라 한 번만

        def 기각처리(self, 기각, 다시):
            if isinstance(기각, 서로소아님) and 기각.자료["기준"] > 1 and self.완화횟수 < 3:
                self.완화횟수 += 1
                return 다시(기각.자료["기준"] // 2)
            return super().기각처리(기각, 다시)
    일들 = [(2j, 10, 1.0, 10), (2j, 10, 1.0, 10), (2j, 10, 1.0, 10)]
    의도 = [G.조합("완화")().판정(*일) for 일 in 일들]
    return (분류(돌림(lambda: 세션(완화_누락M, 일들)), 의도), 분류(돌림(lambda: 세션(틀.조합(T["완화"]), 일들)), 의도),
            "일반: 두 번째 판정부터 완화가 안 됨 / 틀: 다시()의 횟수는 틀이 판정마다 센다 (일어날 수 없음)")


def 실수6():
    """칸(훅) 이름 오타: 집계 → 집게"""
    class 최빈_오타M(G.기본판정):
        def 집게(self, 가중, 해):
            return float(해[int(np.argmax(가중))])

    class 최빈_오타(패턴):
        def 집게(나, 가중, 해):
            return float(해[int(np.argmax(가중))])
    의도 = 세션(G.조합("최빈"))
    return (분류(돌림(lambda: 세션(최빈_오타M)), 의도), 분류(돌림(lambda: 세션(틀.조합(최빈_오타))), 의도),
            "일반: 오타 메서드는 불리지 않고 기본 집계가 조용히 쓰임 / 틀: '알 수 없는 칸' 으로 정의 거부")


def 실수7():
    """칸이 엉뚱한 값을 냄: 0.5 넘는 가중만 평균하려다 그런 칸이 없으면 0으로 나눔 (NaN)"""
    class 집계_NaN_M(G.기본판정):
        def 집계(self, 가중, 해):
            큰 = 가중 > 0.5
            return float(np.sum(가중[큰] * 해[큰]) / np.sum(가중[큰]))

    class 집계_NaN(패턴):
        def 집계(나, 가중, 해):
            큰 = 가중 > 0.5
            return float(np.sum(가중[큰] * 해[큰]) / np.sum(가중[큰]))
    return (분류(돌림(lambda: 세션(집계_NaN_M)), []), 분류(돌림(lambda: 세션(틀.조합(집계_NaN))), []),
            "일반: NaN 이 결과로 나감 / 틀: 집계 칸의 계약(유한한 실수) 위반 → 칸오류 (상태 코드 500, 사유에 패턴 이름)")


def 실수8():
    """변환 칸이 연산자를 모두 걸러 빈 목록을 냄 (|z| < 1 만 남기는 필터에 |z| = 2 입력)"""
    class 작은것만M(G.기본판정):
        def 연산자열(self, 쌍들):
            return [(w, z) for w, z in super().연산자열(쌍들) if abs(z) < 1]

    class 작은것만(패턴):
        def 연산자(나, 쌍들):
            return [(w, z) for w, z in 쌍들 if abs(z) < 1]
    return (분류(돌림(lambda: 세션(작은것만M)), []), 분류(돌림(lambda: 세션(틀.조합(작은것만))), []),
            "일반: 빈 합(0)과 행렬 곱에서 ValueError 로 중단 / 틀: 연산자 칸의 계약(비어 있지 않음) 위반 → 칸오류")


def 실수9():
    """관찰자가 예외를 던짐 (사전에 없는 키를 읽음)"""
    class 깨진관찰M(G.기본판정):
        def __init__(self):
            super().__init__()
            self.구독자들.append(lambda v: {}["없는키"])

    class 깨진관찰(패턴):
        성질 = "투명"

        def 관찰(나, 기록):
            return {}["없는키"]
    의도 = 세션(G.기본판정)
    return (분류(돌림(lambda: 세션(깨진관찰M)), 의도), 분류(돌림(lambda: 세션(틀.조합(깨진관찰))), 의도),
            "일반: 판정 전체가 KeyError 로 중단, 결과도 잃음 / 틀: 결과는 그대로, 실패는 관찰실패에 격리 기록")


def 실수10():
    """다시 판정할 때 기준을 줄이는 것도, 횟수 제한도 빠뜨림 (무한 재시도)"""
    class 무한완화M(G.기본판정):
        def 기각처리(self, 기각, 다시):
            if isinstance(기각, 서로소아님):
                return 다시(기각.자료["기준"])
            return super().기각처리(기각, 다시)

    class 무한완화(패턴):
        def 기각처리(나, 기각, 다시):
            if isinstance(기각, 서로소아님):
                return 다시(기각.자료["기준"])
            return None
    일들 = [(2j, 10, 1.0, 10)]
    의도 = [틀.판정틀().판정(*일들[0])]                       # 완화 없이: 서로소아님 (기각 값)
    return (분류(돌림(lambda: 세션(무한완화M, 일들)), 의도), 분류(돌림(lambda: 세션(틀.조합(무한완화), 일들)), 의도),
            "일반: RecursionError 로 중단 (서비스 거부 위험) / 틀: 다시()는 판정마다 3번까지, 그 뒤엔 기각 값")


def 실수11():
    """두 패턴이 같은 속성 이름(이력)을 서로 다른 뜻으로 씀"""
    class 이력A_M(G.기본판정):
        def __init__(self):
            super().__init__()
            self.이력 = []
            self.구독자들.append(lambda v: self.이력.append(("값", v)))

    class 이력B_M(G.기본판정):
        def __init__(self):
            super().__init__()
            self.이력 = deque(maxlen=3)                     # 같은 이름을 덮어씀
            self.구독자들.append(lambda v: self.이력.append(("최근", v)))

    def 일반():
        d = type("둘", (이력A_M, 이력B_M), {})()
        for 일 in 작업[:5]:
            d.판정(*일)
        return [len(d.이력) == 5 and all(x[0] == "값" for x in d.이력)]   # A의 의도: 값 5개

    class 이력A(패턴):
        성질 = "투명"
        상태 = {"이력": list}

        def 관찰(나, 기록):
            나.이력.append(("값", 기록.결과))

    class 이력B(패턴):
        성질 = "투명"
        상태 = {"이력": lambda: deque(maxlen=3)}

        def 관찰(나, 기록):
            나.이력.append(("최근", 기록.결과))

    def 판정틀():
        d = 틀.조합(이력A, 이력B)()
        for 일 in 작업[:5]:
            d.판정(*일)
        a = d.패턴(이력A).이력
        return [len(a) == 5 and all(x[0] == "값" for x in a)]
    return (분류(돌림(일반), [True]), 분류(돌림(판정틀), [True]),
            "일반: 한 속성을 둘이 같이 써서 A의 기록이 섞이고 잘림 / 틀: 패턴마다 인스턴스가 따로 (일어날 수 없음)")


실수들 = [실수1, 실수2, 실수3, 실수4, 실수5, 실수6, 실수7, 실수8, 실수9, 실수10, 실수11]


def 뜻보존():
    """올바른 패턴 1~3개 조합: 틀과 일반 믹스인의 값이 같은가 (일반 쪽은 사슬 칸을 틀의 차례대로 상속)"""
    이름들 = [x for x in T if x in G.표준]                    # 두 방식에 모두 있는 패턴 11개
    같음수 = 다름 = 건너뜀 = 0
    for k in (1, 2, 3):
        for 묶음 in itertools.combinations(이름들, k):
            틀클래스 = 틀.조합(*(T[x] for x in 묶음))
            if 틀클래스.조합문제:
                건너뜀 += 1
                continue
            차례 = sorted(묶음, key=lambda x: -T[x].순서)       # 일반: MRO 앞쪽이 바깥 → 나중에 적용
            a = 세션(틀클래스, 작업[:4])
            b = 세션(G.조합(*차례), 작업[:4])
            if all(같음(x, y) for x, y in zip(a, b)):
                같음수 += 1
            else:
                다름 += 1
    return {"같음": 같음수, "다름": 다름, "조합 거부(하나 칸 겹침)": 건너뜀}


def 시간():
    결과 = {}
    for 묶음 in [(), ("최빈", "홀수", "관찰"), ("켤레평균", "주파수이동", "완화", "기록")]:
        재기 = {}
        for 이름, cls in (("일반", G.조합(*묶음) if 묶음 else G.기본판정), ("틀", 틀.조합(*(T[x] for x in 묶음)))):
            d = cls()
            d.판정(*작업[0])
            t = time.perf_counter()
            for _ in range(20):
                for 일 in 작업:
                    d.판정(*일)
            재기[이름] = (time.perf_counter() - t) / (20 * len(작업)) * 1e3
        결과["+".join(묶음) or "(패턴 없음)"] = {k: round(v, 3) for k, v in 재기.items()} | {
            "배": round(재기["틀"] / 재기["일반"], 2)}
    return 결과


def main():
    줄들 = []
    for f in 실수들:
        일, 판, 설명 = f()
        줄들.append({"실수": f.__doc__.strip().splitlines()[0], "일반 믹스인": 일, "판정틀": 판, "설명": 설명})
        print(f"{f.__name__:5} 일반={일:8} 틀={판:8} {줄들[-1]['실수']}")
    세기 = lambda 키: {k: sum(x[키] == k for x in 줄들) for k in ("조용히 틀림", "예외로 중단", "거부", "값으로 드러남", "정상")}  # noqa: E731
    요약 = {"일반 믹스인": 세기("일반 믹스인"), "판정틀": 세기("판정틀")}
    보존 = 뜻보존()
    재기 = 시간()
    print("요약:", 요약)
    print("뜻 보존:", 보존)
    print("시간(ms/판정):", 재기)
    with open(os.path.join(여기, "비교실험_결과.json"), "w", encoding="utf-8") as fp:
        json.dump({"실수": 줄들, "요약": 요약, "뜻보존": 보존, "시간_ms": 재기}, fp, ensure_ascii=False, indent=1)
    from 보안 import 저장소
    저장소.기록("비교실험", [(f"실수{i + 1}", x) for i, x in enumerate(줄들)] + [("요약", 요약), ("뜻보존", 보존), ("시간", 재기)])
    return 요약["판정틀"]["조용히 틀림"] == 0 and 요약["판정틀"]["예외로 중단"] == 0 and 보존["다름"] == 0


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
