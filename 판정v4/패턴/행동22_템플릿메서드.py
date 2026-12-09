"""템플릿 메서드
    `판정틀.판정` 자체가 템플릿이다(처음의 4단 형식). 하위 클래스는 훅만 바꾼다.
    try: 종속변수       ← 여기: 훅 `허용`(소수 길이만) / 훅 `집계`(분산)
    for / if / except   ← 상속
"""
import numpy as np

from 핵심 import 판정틀


class 소수길이판정기(판정틀):
    def 허용(self, N, 기준):
        소수 = np.ones(len(N), dtype=bool)
        소수[:2] = False
        for k in range(2, int(len(N) ** 0.5) + 1):
            if 소수[k]:
                소수[k * k::k] = False
        return 소수


class 분산판정기(판정틀):
    def 집계(self, 가중, 해):
        평균 = 가중 @ 해
        return float(가중 @ (해 - 평균) ** 2)


def 시연():
    a = 판정틀().판정(2j, 2000, 0.3, 6)
    b = 소수길이판정기().판정(2j, 2000, 0.3, 6)
    c = 분산판정기().판정(2j, 2000, 0.3, 6)
    assert a != b and c >= 0
    return {"기본": a, "소수길이": b, "분산": c}
