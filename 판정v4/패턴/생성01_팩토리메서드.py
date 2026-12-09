"""팩토리 메서드
    for 미분연산자      ← 여기: 하위 판정기가 `연산자()`로 무엇을 넣을지 만든다
    if 독립시행         ← 상속
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속
"""
from 핵심 import 판정틀


class 연산자판정기(판정틀):
    연산자모양 = "자유"                                  # 연산자 자리에 None(기본 연산자)을 받는다

    def 연산자(self):                                  # 팩토리 메서드
        return NotImplemented

    def 연산자열(self, 연산자들):
        return super().연산자열(self.연산자() if 연산자들 is None else 연산자들)


class 진동판정기(연산자판정기):
    ω = 2.0

    def 연산자(self):
        return 1j * self.ω                               # y'' = -ω²y


class 감쇠판정기(연산자판정기):
    γ = 0.5

    def 연산자(self):
        return -self.γ + 0j                              # y' = -γy


def 시연():
    진동 = 진동판정기().판정(None, 2000, 0.3, 6)
    감쇠 = 감쇠판정기().판정(None, 2000, 0.3, 6)
    assert -1 < 진동 < 1 and 0 < 감쇠 < 1
    return {"진동": 진동, "감쇠": 감쇠}
