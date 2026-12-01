"""이터레이터
    for 미분연산자      ← 상속
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속 — 반복자는 네 칸 바깥에서 확률을 훑음
    판정을 지연 계산으로 훑는다. 파이썬 내장 `map`은 C 수준 반복자라
    · `for`로 그대로 쓸 수 있고(관용구 유지)
    · 끝날 때 파이썬 수준 StopIteration을 던지지 않는다(raise 0, 테스트로 확인)
    · 필요한 만큼만 계산한다(지연)
    네 칸은 상속.
"""
from itertools import islice

from 핵심 import 판정틀


class 확률훑기:
    def __init__(self, 판정기, 확률들, 연산자=2j, 횟수=1000, 기준=7):
        self.판정기, self.확률들 = 판정기, 확률들
        self.연산자, self.횟수, self.기준 = 연산자, 횟수, 기준
        self.계산수 = 0

    def _하나(self, p):
        self.계산수 += 1
        return p, self.판정기.판정(self.연산자, self.횟수, p, self.기준)

    def __iter__(self):
        return map(self._하나, self.확률들)


def 시연():
    훑기 = 확률훑기(판정틀(), [0.1, 0.3, 0.5, 0.7, 0.9])
    앞둘 = list(islice(훑기, 2))
    assert 훑기.계산수 == 2                                # 지연: 필요한 것만
    전체 = [값 for 값 in 훑기]                              # 관용구 그대로
    assert len(전체) == 5 and 전체[:2] == 앞둘
    return {"훑기": 전체}
