"""인터프리터
    try: 종속변수       ← 여기: '적분구간 길이 N과 기준이 서로소인 칸만 허용'을 작은 언어로 일반화
                          예) 서로소(6) & ~짝수() & 이상(2)
    for / if / except   ← 상속
"""
import numpy as np

from 핵심 import 판정틀


class 식:
    def __and__(self, b):
        return 그리고(self, b)

    def __or__(self, b):
        return 또는(self, b)

    def __invert__(self):
        return 아님(self)


class 서로소(식):
    def __init__(self, k):
        self.k = k

    def 해석(self, N):
        return np.gcd(N, self.k) == 1


class 짝수(식):
    def 해석(self, N):
        return N % 2 == 0


class 이상(식):
    def __init__(self, k):
        self.k = k

    def 해석(self, N):
        return N >= self.k


class 그리고(식):
    def __init__(self, a, b):
        self.a, self.b = a, b

    def 해석(self, N):
        return self.a.해석(N) & self.b.해석(N)


class 또는(식):
    def __init__(self, a, b):
        self.a, self.b = a, b

    def 해석(self, N):
        return self.a.해석(N) | self.b.해석(N)


class 아님(식):
    def __init__(self, a):
        self.a = a

    def 해석(self, N):
        return ~self.a.해석(N)


class 조건판정기(판정틀):
    def __init__(self, 조건, **kw):
        super().__init__(**kw)
        self.조건 = 조건

    def 허용(self, N, 기준):
        return self.조건.해석(N)


def 시연():
    조건 = 서로소(6) & ~짝수() & 이상(2)
    N = np.arange(13)
    assert list(N[조건.해석(N)]) == [5, 7, 11]
    return {"허용(0~12)": [int(x) for x in N[조건.해석(N)]], "결과": 조건판정기(조건).판정(2j, 2000, 0.3, 1)}
