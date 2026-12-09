"""빌더
    판정(연산자들, 횟수, 확률, 기준) 의 인자 네 개와 판정틀 설정을 단계별로 조립한다.
    for / if / try / except ← 모두 상속
"""
from typing import NamedTuple

from 핵심 import 판정틀


class 판정설정(NamedTuple):
    연산자: complex
    횟수: int
    확률: float
    기준: int
    차수: int


class 판정설정빌더:
    def __init__(self):
        self._값 = dict(연산자=1j, 횟수=100, 확률=0.5, 기준=1, 차수=2)

    def 연산자(self, v):
        self._값["연산자"] = v
        return self

    def 시행(self, 횟수, 확률):
        self._값.update(횟수=횟수, 확률=확률)
        return self

    def 기준(self, v):
        self._값["기준"] = v
        return self

    def 차수(self, v):
        self._값["차수"] = v
        return self

    def 만들기(self):
        s = 판정설정(**self._값)
        return s if 0 <= s.확률 <= 1 and s.횟수 > 0 and s.차수 >= 1 else None   # 실패도 값


def 판정(s):
    d = 판정틀()
    d.차수 = s.차수
    return d.판정(s.연산자, s.횟수, s.확률, s.기준)


def 시연():
    s = 판정설정빌더().연산자(2j).시행(2000, 0.3).기준(6).차수(3).만들기()
    assert s is not None and 판정설정빌더().시행(10, 1.5).만들기() is None
    return {"결과": 판정(s)}
